# ShutHost for Home Assistant (prototype)

Add-on + custom integration for [ShutHost](https://github.com/9SMTM6/shuthost): wake PCs via Wake-on-LAN and shut them down via the ShutHost host agent, coordinated through leases. Uses upstream release binaries unchanged.

- `shuthost/`: add-on running `shuthost_coordinator` (release 1.9.6).
- `custom_components/shuthost/`: integration. Per host: a **Lease** switch (on = HA holds a lease, host wakes; off = HA releases, host shuts down once no one else holds a lease) and a **Power state** sensor (`online`/`offline`/`waking`/`shutting_down`).

## Networking (WoL)

The add-on uses `host_network: true`. WoL magic packets go to `255.255.255.255:9` and agents announce themselves via UDP broadcast on 5757; both only work on the LAN segment of the HA host. macvlan is not needed (and the Supervisor doesn't offer it). Hosts on another VLAN need a directed-broadcast/WoL relay on the router.

## Install

1. Add-on store → ⋮ → Repositories → `https://github.com/LMaier-dev/shuthost-homeassistant`, install **ShutHost Coordinator**. (Private repo: the Supervisor cannot clone it; until it is public, copy `shuthost/` to `/addons/shuthost` and install it from "Local add-ons".)
2. Copy `custom_components/shuthost` to `/config/custom_components/` (or add the repo to HACS as a custom integration), restart HA.
3. Install the host agent on each PC (see upstream docs / the coordinator web UI), and put its entry into the add-on options:

   ```yaml
   auth_token: "web-ui-login-token"   # optional, else generated and logged once
   hosts:
     - name: gaming-pc
       ip: 192.168.1.50
       mac: "AA:BB:CC:DD:EE:FF"
       port: 9090
       shared_secret: "<from agent install>"
   clients: []                        # other M2M clients (scripts, laptops)
   ```

4. Start the add-on. It announces itself to HA; confirm the discovered **ShutHost** integration.

The add-on creates a dedicated `homeassistant` client with a persisted random secret and passes it to the integration through Supervisor discovery. The web UI is served over HTTPS with a self-signed cert because the coordinator only sets `Secure` login cookies.

Without the add-on (coordinator elsewhere): add the integration manually with the coordinator URL and a `[clients.<id>]` entry from its config.

## Known limits

- Host list uses `/api/hosts_status`, which upstream marks as unstable for M2M (`frontendpointV1` kill switch). If it breaks, the integration logs 403 "Outdated client version"; bump `FRONTEND_ENDPOINT_VERSION` in `api.py`. Per-host status/leases use the stable `/api/m2m/*`.
- The switch shows only HA's own lease, not leases held by other clients or the web UI.
- Polling every 5 s, HMAC timestamps must be within ±30 s of the coordinator clock.
- Arch: amd64/aarch64 only (upstream ships no armv7 builds).

## Tests

Live test against real binaries (needs `shuthost_coordinator` and `shuthost_host_agent` from the upstream release in `<bin>`):

```sh
sh tests/run_stack.sh <bin> ~/e2e/data
SHUTHOST_TEST_DATA=~/e2e/data pytest
```
