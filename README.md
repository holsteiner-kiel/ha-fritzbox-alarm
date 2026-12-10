# FRITZ!Box Alarm

Home Assistant custom integration for the **alarm clocks (Wecker) of an AVM FRITZ!Box**. It reads every alarm configured under *Telefonie → Wecker* via TR-064 and shows its time, weekdays, phone and whether it is switched on. Local polling, no cloud.

The built-in FRITZ!Box Tools integration talks to the same TR-064 interface but does not expose the alarm clocks; this integration fills that gap.

> Read-only. Requires Home Assistant 2025.2 or newer.

## Features

- UI setup with host, port, username and password
- One device per FRITZ!Box, with model, firmware and serial number
- Per alarm clock:
  - Sensor **Alarm *n* time** (`HH:MM`)
  - Binary sensor **Alarm *n* enabled**
  - Attributes `alarm_name`, `weekdays` and `phone` on both entities
- Polling every 60 seconds
- Re-authentication when the FRITZ!Box rejects the credentials
- Diagnostics download with host, credentials and serial number redacted
- English and German translations

## Requirements

- TR-064 access enabled on the FRITZ!Box: *Heimnetz → Netzwerk → Netzwerkeinstellungen → Zugriff für Anwendungen zulassen*
- A FRITZ!Box user with the **telephony** permission (*System → FRITZ!Box-Benutzer*)
- The integration connects via HTTPS to port **49443** (the FRITZ!Box's self-signed certificate is accepted)

## Installation via HACS custom repository

1. Open HACS
2. Open the three-dot menu and choose **Custom repositories**
3. Add `https://github.com/holsteiner-kiel/ha-fritzbox-alarm`, category **Integration**
4. Install **FRITZ!Box Alarm**
5. Restart Home Assistant
6. Add the integration under **Settings → Devices & services**

### Manual installation

Copy `custom_components/fritzbox_alarm` into the `custom_components` folder of your Home Assistant configuration and restart.

## Entities

| Entity | State | Attributes |
|---|---|---|
| `sensor.<box>_alarm_<n>_time` | Alarm time, e.g. `07:00` | `alarm_name`, `weekdays`, `phone` |
| `binary_sensor.<box>_alarm_<n>_enabled` | `on` when the alarm is switched on | `alarm_name`, `weekdays`, `phone` |

Entity IDs follow your Home Assistant language; with German they read e.g. `sensor.fritz_box_7590_wecker_1_uhrzeit`.

`weekdays` is passed through as the FRITZ!Box reports it, e.g. `MO,TU,WE,TH,FR`; it is empty for a one-time alarm. `phone` is the phone the alarm rings on, e.g. `DECT: Schlafzimmer`.

## How it works

The integration uses the TR-064 service `X_VoIP` with the actions `X_AVM-DE_GetNumberOfAlarmClocks` and `X_AVM-DE_GetAlarmClock`, plus `DeviceInfo:GetInfo` for the device identity. No extra Python packages are needed.

## Development

```bash
pip install -r requirements_test.txt
pytest
```

## License

MIT
