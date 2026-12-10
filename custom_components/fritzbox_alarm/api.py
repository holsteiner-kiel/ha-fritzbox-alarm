"""Read-only TR-064 client for FRITZ!Box alarm clocks (service X_VoIP)."""

from __future__ import annotations

import ssl
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass

SOAP_NS = "http://schemas.xmlsoap.org/soap/envelope/"

VOIP_SERVICE = "urn:dslforum-org:service:X_VoIP:1"
VOIP_PATH = "/upnp/control/x_voip"
DEVICEINFO_SERVICE = "urn:dslforum-org:service:DeviceInfo:1"
DEVICEINFO_PATH = "/upnp/control/deviceinfo"

MAX_ALARMS = 50


class FritzAlarmError(Exception):
    """Raised when the FRITZ!Box query fails."""


class FritzAlarmAuthError(FritzAlarmError):
    """Raised when the FRITZ!Box rejects the credentials or permissions."""


@dataclass(frozen=True, slots=True)
class FritzAlarm:
    """One alarm clock as reported by X_AVM-DE_GetAlarmClock."""

    index: int
    enabled: bool | None
    name: str
    time: str | None
    weekdays: str
    phone: str

    @classmethod
    def from_response(cls, index: int, data: dict[str, str]) -> FritzAlarm:
        raw_enabled = data.get("NewX_AVM-DE_AlarmClockEnable")
        raw_time = data.get("NewX_AVM-DE_AlarmClockTime", "")
        if len(raw_time) == 4 and raw_time.isdigit():
            time: str | None = f"{raw_time[:2]}:{raw_time[2:]}"
        else:
            time = raw_time or None
        return cls(
            index=index,
            enabled=None if raw_enabled is None else raw_enabled in ("1", "true", "True"),
            name=data.get("NewX_AVM-DE_AlarmClockName", ""),
            time=time,
            weekdays=data.get("NewX_AVM-DE_AlarmClockWeekdays", ""),
            phone=data.get("NewX_AVM-DE_AlarmClockPhoneName", ""),
        )


@dataclass(frozen=True, slots=True)
class FritzDeviceInfo:
    """Identity of the FRITZ!Box from DeviceInfo:GetInfo."""

    serial_number: str | None
    model: str | None
    sw_version: str | None


class FritzAlarmClient:
    """Blocking client; Home Assistant runs it in the executor."""

    def __init__(self, host: str, port: int, username: str, password: str) -> None:
        self._base_url = f"https://{host}:{port}"
        # The FRITZ!Box uses a self-signed certificate on the TR-064 port.
        # A bare context loads no CA files, so building it does not block.
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        passwords = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        passwords.add_password(None, self._base_url, username, password)
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPDigestAuthHandler(passwords),
            urllib.request.HTTPSHandler(context=context),
        )

    def _call(
        self,
        service: str,
        path: str,
        action: str,
        arguments: dict[str, str] | None = None,
    ) -> dict[str, str]:
        envelope = ET.Element(
            f"{{{SOAP_NS}}}Envelope",
            {f"{{{SOAP_NS}}}encodingStyle": "http://schemas.xmlsoap.org/soap/encoding/"},
        )
        body = ET.SubElement(envelope, f"{{{SOAP_NS}}}Body")
        method = ET.SubElement(body, f"{{{service}}}{action}")
        for name, value in (arguments or {}).items():
            ET.SubElement(method, name).text = value
        request = urllib.request.Request(
            self._base_url + path,
            data=ET.tostring(envelope, encoding="utf-8", xml_declaration=True),
            headers={
                "Content-Type": 'text/xml; charset="utf-8"',
                "SOAPAction": f'"{service}#{action}"',
            },
            method="POST",
        )
        try:
            with self._opener.open(request, timeout=15) as response:
                xml_data = response.read()
        except urllib.error.HTTPError as err:
            if err.code in (401, 403):
                raise FritzAlarmAuthError(
                    "FRITZ!Box rejected the credentials or the user lacks the telephony permission"
                ) from err
            raise FritzAlarmError(f"HTTP {err.code} for {action}") from err
        except (OSError, urllib.error.URLError) as err:
            raise FritzAlarmError(f"Connection failed: {err}") from err

        try:
            root = ET.fromstring(xml_data)
        except ET.ParseError as err:
            raise FritzAlarmError(f"Invalid XML response for {action}") from err
        result = root.find(f".//{{{service}}}{action}Response")
        if result is None:
            raise FritzAlarmError(f"Missing response element for {action}")
        return {element.tag.rsplit("}", 1)[-1]: element.text or "" for element in result}

    def get_alarms(self) -> dict[int, FritzAlarm]:
        """Return all alarm clocks, keyed by their zero-based index."""
        count_data = self._call(VOIP_SERVICE, VOIP_PATH, "X_AVM-DE_GetNumberOfAlarmClocks")
        try:
            count = int(count_data["NewX_AVM-DE_NumberOfAlarmClocks"])
        except (KeyError, ValueError) as err:
            raise FritzAlarmError("FRITZ!Box did not return an alarm count") from err
        if not 0 <= count <= MAX_ALARMS:
            raise FritzAlarmError(f"Unexpected alarm count: {count}")
        return {
            index: FritzAlarm.from_response(
                index,
                self._call(
                    VOIP_SERVICE, VOIP_PATH, "X_AVM-DE_GetAlarmClock", {"NewIndex": str(index)}
                ),
            )
            for index in range(count)
        }

    def get_device_info(self) -> FritzDeviceInfo:
        """Return serial number, model and firmware of the FRITZ!Box."""
        data = self._call(DEVICEINFO_SERVICE, DEVICEINFO_PATH, "GetInfo")
        return FritzDeviceInfo(
            serial_number=data.get("NewSerialNumber") or None,
            model=data.get("NewModelName") or None,
            sw_version=data.get("NewSoftwareVersion") or None,
        )
