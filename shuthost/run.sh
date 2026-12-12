#!/bin/sh
set -eu
DATA=${DATA:-/data}
OPTS=$DATA/options.json
CFG=$DATA/config.toml
SUPERVISOR=http://supervisor

# The add-on owns a dedicated M2M client for HA; its secret survives restarts so the integration keeps working.
[ -s "$DATA/ha_client_secret" ] || (umask 077; head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n' > "$DATA/ha_client_secret")
HA_SECRET=$(cat "$DATA/ha_client_secret")

PORT=8080
if [ -n "${SUPERVISOR_TOKEN:-}" ]; then
  # Users may remap the port in the add-on network settings; with host networking that is the listen port.
  PORT=$(curl -fsS -m 10 -H "Authorization: Bearer $SUPERVISOR_TOKEN" "$SUPERVISOR/addons/self/info" \
    | jq -r '.data.network["8080/tcp"] // 8080') || PORT=8080
fi

# jq's tojson output is a valid TOML basic string, so user values cannot break out of the document.
umask 077
jq -r --arg port "$PORT" --arg ha_secret "$HA_SECRET" '
  "[server]",
  "port = \($port)",
  "bind = \"0.0.0.0\"",
  "",
  "[server.tls]",
  "cert_path = \"tls_cert.pem\"",
  "key_path = \"tls_key.pem\"",
  "persist_self_signed = true",
  "",
  "[server.auth.token]",
  (if (.auth_token // "") != "" then "token = \(.auth_token | tojson)" else empty end),
  "",
  "[db]",
  "path = \"shuthost.db\"",
  "",
  "[hosts]",
  (.hosts[] | "[hosts.\(.name | tojson)]",
     "ip = \(.ip | tojson)",
     "mac = \(.mac | tojson)",
     "port = \(.port // 9090)",
     "shared_secret = \(.shared_secret | tojson)", ""),
  "[clients]",
  "[clients.homeassistant]",
  "shared_secret = \($ha_secret | tojson)",
  (.clients[] | select(.name != "homeassistant") | "[clients.\(.name | tojson)]",
     "shared_secret = \(.shared_secret | tojson)")
' "$OPTS" > "$CFG"

if [ -n "${SUPERVISOR_TOKEN:-}" ]; then
  # HA core runs in the host network namespace as well, so loopback reaches us; the cert is self-signed.
  jq -n --arg port "$PORT" --arg secret "$HA_SECRET" \
    '{service: "shuthost", config: {host: "127.0.0.1", port: ($port|tonumber), ssl: true, client_id: "homeassistant", shared_secret: $secret}}' \
    | curl -fsS -X POST -H "Authorization: Bearer $SUPERVISOR_TOKEN" -H "Content-Type: application/json" \
        --data @- "$SUPERVISOR/discovery" >/dev/null \
    && echo "Announced ShutHost to Home Assistant" || echo "WARNING: discovery announcement failed"
fi

exec ${COORDINATOR:-/usr/sbin/shuthost_coordinator} control-service --config "$CFG"
