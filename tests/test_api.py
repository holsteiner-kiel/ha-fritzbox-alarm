"""Parsing of TR-064 responses."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from custom_components.fritzbox_alarm.api import (
    FritzAlarm,
    FritzAlarmClient,
    FritzAlarmError,
)

RESPONSES = {
    "X_AVM-DE_GetNumberOfAlarmClocks": "<NewX_AVM-DE_NumberOfAlarmClocks>1</NewX_AVM-DE_NumberOfAlarmClocks>",
    "X_AVM-DE_GetAlarmClock": (
        "<NewX_AVM-DE_AlarmClockEnable>1</NewX_AVM-DE_AlarmClockEnable>"
        "<NewX_AVM-DE_AlarmClockName>Wecker 1</NewX_AVM-DE_AlarmClockName>"
        "<NewX_AVM-DE_AlarmClockTime>0700</NewX_AVM-DE_AlarmClockTime>"
        "<NewX_AVM-DE_AlarmClockWeekdays>MO,FR</NewX_AVM-DE_AlarmClockWeekdays>"
        "<NewX_AVM-DE_AlarmClockPhoneName>DECT: Schlafzimmer</NewX_AVM-DE_AlarmClockPhoneName>"
    ),
}


def envelope(action: str, inner: str) -> bytes:
    return (
        '<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/">'
        f'<s:Body><u:{action}Response xmlns:u="urn:dslforum-org:service:X_VoIP:1">'
        f"{inner}</u:{action}Response></s:Body></s:Envelope>"
    ).encode()


def fake_open(request, timeout):
    action = request.get_header("Soapaction").strip('"').split("#")[1]
    response = MagicMock()
    response.__enter__.return_value.read.return_value = envelope(action, RESPONSES[action])
    return response


def test_get_alarms_parses_response():
    client = FritzAlarmClient("fritz.box", 49443, "user", "pw")
    with patch.object(client._opener, "open", side_effect=fake_open):
        alarms = client.get_alarms()
    assert alarms == {0: FritzAlarm(0, True, "Wecker 1", "07:00", "MO,FR", "DECT: Schlafzimmer")}


def test_missing_count_raises():
    client = FritzAlarmClient("fritz.box", 49443, "user", "pw")
    response = MagicMock()
    response.__enter__.return_value.read.return_value = envelope("X_AVM-DE_GetNumberOfAlarmClocks", "")
    with patch.object(client._opener, "open", return_value=response), pytest.raises(FritzAlarmError):
        client.get_alarms()


@pytest.mark.parametrize(
    ("raw", "expected"), [("0630", "06:30"), ("", None), ("6:30", "6:30")]
)
def test_time_format(raw, expected):
    assert FritzAlarm.from_response(0, {"NewX_AVM-DE_AlarmClockTime": raw}).time == expected


def test_enabled_unknown_when_missing():
    assert FritzAlarm.from_response(0, {}).enabled is None
