# Hikvision doorbell: stop ringing when the door opens

[Deutsch](README.de.md)

An [AppDaemon](https://appdaemon.readthedocs.io) app for Home Assistant and Hikvision video intercom door stations.

- **Stop the ringing**: when the front door opens (any door contact in Home Assistant), the app tells the
  door station to hang up. The indoor stations and the Hik-Connect app stop ringing: someone has
  already opened the door.
- **Open the door from Home Assistant** (optional): pressing an `input_button` opens the station's lock relay.

Both talk to the station directly over its local ISAPI (HTTP, digest authentication). No cloud, no
integration needed.

## Devices

| Door station | Status |
|---|---|
| DS-KV9503-WBE1 | tested |
| other Hikvision door stations (DS-KV6113, DS-KV8xxx, DS-KD8003, …) | **untested**. They use the same ISAPI endpoints, so they will probably work. Please report back in an issue |

## Requirements

- Home Assistant with the [AppDaemon](https://github.com/hassio-addons/addon-appdaemon) app (add-on)
- The door station on your local network, and a user/password for it (the one you use in the web interface or for ISAPI)
- A door contact in Home Assistant (`binary_sensor`, `on` = open), e.g. a Zigbee or Shelly sensor
- Optional: an `input_button` helper to open the door

## Installation

1. Copy [`apps/hik_door.py`](apps/hik_door.py) into the AppDaemon apps folder
   (with the AppDaemon app: `/addon_configs/a0d7b954_appdaemon/apps/`, called `/app_configs/…` in the Terminal & SSH app since Home Assistant 2026).
2. Add the block from [`apps/apps.yaml.example`](apps/apps.yaml.example) to your `apps.yaml` and adjust it.
3. Put the credentials into AppDaemon's `secrets.yaml` (next to `appdaemon.yaml`):

   ```yaml
   hik_user: admin
   hik_password: your-password
   ```

4. Optional: create a helper *Settings → Devices & services → Helpers → Button*, e.g. `input_button.open_front_door`,
   and put it on a dashboard.

AppDaemon loads the app by itself. Its log shows `hik_door ready (station …, relay 1)`.

## Options

| Option | Required | Default | Meaning |
|---|---|---|---|
| `host` | yes | | IP address or host name of the door station |
| `user`, `password` | yes | | login of the door station |
| `door_sensor` | yes | | door contact (`on` = open); a single entity or a list |
| `open_button` | no | | `input_button` that opens the lock relay |
| `relay` | no | `1` | lock relay of the station |
| `hangup_cmd` | no | `hangUp` | command sent when the door opens. If your station refuses it, try `reject` |

## How it works

| Action | Request |
|---|---|
| Hang up | `PUT /ISAPI/VideoIntercom/callSignal?format=json` with `{"CallSignal": {"cmdType": "hangUp"}}` |
| Open the door | `PUT /ISAPI/AccessControl/RemoteControl/door/<relay>` with `<RemoteControlDoor><cmd>open</cmd></RemoteControlDoor>` |

The hang-up is sent every time the door opens, whether or not a call is ringing. The station ignores it when idle.

Test it from a shell:

```bash
curl --digest -u admin:PASSWORD -X PUT -H 'Content-Type: application/json' \
  -d '{"CallSignal":{"cmdType":"hangUp"}}' \
  'http://192.168.1.50/ISAPI/VideoIntercom/callSignal?format=json'
```

## Troubleshooting

| Log | Meaning |
|---|---|
| `HTTP 401` | wrong user or password. Before v1.0.1 also every command more than ~45 s after the previous one (reused digest nonce): update `hik_door.py` |
| `HTTP 400` / `notSupport` for the hang-up | set `hangup_cmd: reject` |
| `failed: … timed out` | wrong IP, or the station is not reachable from Home Assistant |
| nothing when the door opens | check that the door sensor really goes from `off` to `on` |

## License

MIT, see [LICENSE](LICENSE). Not affiliated with Hikvision.
