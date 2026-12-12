#!/bin/sh
# Starts the add-on's run.sh with real release binaries plus a fake host agent, for tests/test_live.py.
# Usage: tests/run_stack.sh <bin dir with shuthost_coordinator + shuthost_host_agent> <data dir>
set -eu
BIN=$1 DATA=$2
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$DATA"
cat > "$DATA/options.json" <<'E'
{"auth_token":"tok-123","hosts":[{"name":"pc1","ip":"127.0.0.1","mac":"AA:BB:CC:DD:EE:FF","port":9191,"shared_secret":"hostsecret\"x"}],"clients":[{"name":"laptop","shared_secret":"ls"}]}
E
DATA=$DATA COORDINATOR=$BIN/shuthost_coordinator sh "$HERE/../shuthost/run.sh" > "$DATA/coord.log" 2>&1 &
echo $! > "$DATA/coord.pid"
# `shutdown` just stops the agent, so the coordinator sees the host go offline.
SHUTHOST_SHARED_SECRET='hostsecret"x' "$BIN/shuthost_host_agent" service -p 9191 \
  -c "touch $DATA/shutdown_called; kill \$PPID" --init-system sh --script-path /tmp/x > "$DATA/agent.log" 2>&1 &
echo $! > "$DATA/agent.pid"
sleep 3
