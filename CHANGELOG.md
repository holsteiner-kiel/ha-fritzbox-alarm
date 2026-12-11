# Changelog

## 0.1.1

### Added
- Alarm icons: `mdi:alarm` for the alarm time, `mdi:alarm-check` / `mdi:alarm-off` for the enabled sensor depending on its state.

## 0.1.0

First public release, renamed from the private `fritzbox_wecker` integration.

### Changed
- Domain `fritzbox_wecker` → `fritzbox_alarm`. Existing installations have to remove the old integration and set this one up again; entity IDs change.
- The device is identified by the FRITZ!Box serial number instead of its IP address, so a new IP no longer creates a new device.
- Entity names are translated (English, German); attributes are named `alarm_name`, `weekdays` and `phone` (previously `wecker_name`, `wochentage`, `telefon`).
- The TR-064 port is configurable (default 49443).
- No default host or username is prefilled in the setup form.

### Added
- Device model, firmware and serial number from `DeviceInfo:GetInfo`.
- Re-authentication flow when the FRITZ!Box rejects the credentials.
- Diagnostics download.
- HACS metadata, validation workflow and tests.
