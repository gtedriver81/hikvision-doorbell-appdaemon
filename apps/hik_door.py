"""
hik_door - AppDaemon app for Hikvision video intercom door stations.

1. A door contact in Home Assistant opens  -> the door station hangs up,
   so it stops ringing (sent every time, whether a call is active or not).
2. An input_button in Home Assistant is pressed (optional) -> the door
   station's lock relay opens.

Both use the station's ISAPI over HTTP with digest authentication.
Tested with the DS-KV9503-WBE1. Other Hikvision door stations use the same
ISAPI endpoints and will probably work, but are untested.
"""

import requests
from requests.auth import HTTPDigestAuth
from appdaemon.plugins.hass import Hass


class HikDoor(Hass):

    def initialize(self):
        for key in ("host", "user", "password", "door_sensor"):
            if key not in self.args:
                self.log(f"'{key}' is missing in apps.yaml", level="ERROR")
                return

        self._base = f"http://{self.args['host']}"
        # Keep the credentials, not an HTTPDigestAuth object: the station drops a digest
        # nonce after less than 45 s, and a reused HTTPDigestAuth sends the old one -> 401.
        self._user, self._pw = self.args["user"], self.args["password"]
        self._relay = int(self.args.get("relay", 1))
        self._hangup_cmd = self.args.get("hangup_cmd", "hangUp")

        # door opens -> hang up (one sensor or a list of sensors)
        sensors = self.args["door_sensor"]
        for sensor in sensors if isinstance(sensors, list) else [sensors]:
            self.listen_state(self.on_door_open, sensor, old="off", new="on")

        # input_button: its state is the time of the last press
        if self.args.get("open_button"):
            self.listen_state(self.on_open_button, self.args["open_button"])

        self.log(f"hik_door ready (station {self.args['host']}, relay {self._relay})")

    # ------------------------------------------------------------------

    def on_door_open(self, entity, attribute, old, new, **kwargs):
        self._put(
            "/ISAPI/VideoIntercom/callSignal?format=json",
            json={"CallSignal": {"cmdType": self._hangup_cmd}},
            label=f"Hang up ({self._hangup_cmd})",
        )

    def on_open_button(self, entity, attribute, old, new, **kwargs):
        if new in (None, "unavailable", "unknown") or old in (None, "unavailable", "unknown"):
            return  # restart / reload, not a real button press
        self._put(
            f"/ISAPI/AccessControl/RemoteControl/door/{self._relay}",
            data="<RemoteControlDoor><cmd>open</cmd></RemoteControlDoor>",
            headers={"Content-Type": "application/xml"},
            label=f"Open door (relay {self._relay})",
        )

    # ------------------------------------------------------------------

    def _put(self, path, label, **kwargs):
        try:
            # log in fresh every time (new nonce)
            r = requests.put(self._base + path, auth=HTTPDigestAuth(self._user, self._pw), timeout=5, **kwargs)
            level = "INFO" if r.ok else "WARNING"
            self.log(f"{label}: HTTP {r.status_code} {r.text[:200].strip()}", level=level)
        except requests.RequestException as e:
            self.log(f"{label} failed: {e}", level="ERROR")
