# Hikvision-Türklingel: Klingeln beenden, wenn die Tür aufgeht

[English](README.md)

Eine [AppDaemon](https://appdaemon.readthedocs.io)-App für Home Assistant und Hikvision-Türstationen.

- **Klingeln beenden**: Sobald die Haustür aufgeht (ein beliebiger Türkontakt in Home Assistant), legt die
  Türstation auf. Innenstationen und Hik-Connect-App hören auf zu klingeln, denn es hat ja schon jemand aufgemacht.
- **Tür aus Home Assistant öffnen** (optional): Ein Druck auf einen `input_button` löst das Türöffner-Relais der Station aus.

Beides geht direkt über die lokale ISAPI-Schnittstelle der Station (HTTP, Digest-Anmeldung). Keine Cloud, keine
Integration nötig.

## Geräte

| Türstation | Stand |
|---|---|
| DS-KV9503-WBE1 | getestet |
| andere Hikvision-Türstationen (DS-KV6113, DS-KV8xxx, DS-KD8003, …) | **ungetestet**. Sie nutzen dieselben ISAPI-Befehle und funktionieren daher wahrscheinlich. Rückmeldung gern als Issue |

## Voraussetzungen

- Home Assistant mit der [AppDaemon](https://github.com/hassio-addons/addon-appdaemon)-App (Add-on)
- Die Türstation im lokalen Netz und ein Benutzer mit Passwort dafür (wie für die Weboberfläche)
- Ein Türkontakt in Home Assistant (`binary_sensor`, `on` = offen), z. B. ein Zigbee- oder Shelly-Sensor
- Optional: ein `input_button`-Helfer zum Öffnen

## Installation

1. [`apps/hik_door.py`](apps/hik_door.py) in den AppDaemon-Ordner `apps` kopieren
   (bei der AppDaemon-App: `/addon_configs/a0d7b954_appdaemon/apps/`, in der App „Terminal & SSH“ seit Home Assistant 2026 `/app_configs/…`).
2. Den Block aus [`apps/apps.yaml.example`](apps/apps.yaml.example) in die eigene `apps.yaml` einfügen und anpassen.
3. Zugangsdaten in die `secrets.yaml` von AppDaemon (neben `appdaemon.yaml`):

   ```yaml
   hik_user: admin
   hik_password: dein-passwort
   ```

4. Optional: Helfer anlegen unter *Einstellungen → Geräte & Dienste → Helfer → Taste*, z. B. `input_button.open_front_door`,
   und aufs Dashboard legen.

AppDaemon lädt die App von selbst. Im Log steht dann `hik_door ready (station …, relay 1)`.

## Optionen

| Option | Pflicht | Standard | Bedeutung |
|---|---|---|---|
| `host` | ja | | IP-Adresse oder Hostname der Türstation |
| `user`, `password` | ja | | Anmeldung an der Türstation |
| `door_sensor` | ja | | Türkontakt (`on` = offen); eine Entität oder eine Liste |
| `open_button` | nein | | `input_button`, der das Türöffner-Relais auslöst |
| `relay` | nein | `1` | Relais der Station |
| `hangup_cmd` | nein | `hangUp` | Befehl beim Öffnen der Tür. Lehnt die Station ihn ab, `reject` probieren |

## So funktioniert es

| Aktion | Anfrage |
|---|---|
| Auflegen | `PUT /ISAPI/VideoIntercom/callSignal?format=json` mit `{"CallSignal": {"cmdType": "hangUp"}}` |
| Tür öffnen | `PUT /ISAPI/AccessControl/RemoteControl/door/<relay>` mit `<RemoteControlDoor><cmd>open</cmd></RemoteControlDoor>` |

Das Auflegen wird bei jedem Öffnen der Tür gesendet, egal ob gerade geklingelt wird. Ohne Anruf ignoriert die Station es.

Test von der Kommandozeile:

```bash
curl --digest -u admin:PASSWORT -X PUT -H 'Content-Type: application/json' \
  -d '{"CallSignal":{"cmdType":"hangUp"}}' \
  'http://192.168.1.50/ISAPI/VideoIntercom/callSignal?format=json'
```

## Fehlersuche

| Log | Bedeutung |
|---|---|
| `HTTP 401` | Benutzer oder Passwort falsch. Vor v1.0.1 auch bei jedem Befehl, der mehr als ~45 s nach dem vorigen kam (wiederverwendete Digest-Nonce): `hik_door.py` aktualisieren |
| `HTTP 400` / `notSupport` beim Auflegen | `hangup_cmd: reject` setzen |
| `failed: … timed out` | falsche IP, oder die Station ist von Home Assistant aus nicht erreichbar |
| nichts passiert beim Öffnen | prüfen, ob der Türkontakt wirklich von `off` auf `on` wechselt |

## Lizenz

MIT, siehe [LICENSE](LICENSE). Kein offizielles Hikvision-Projekt.
