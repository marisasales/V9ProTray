<h1 align="center">V9ProTray</h1>

<p align="center">
  <img src="assets/app.png" alt="V9ProTray app icon" title="MCHOSE V9 Pro battery monitor" width="180">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.1.0-blue" alt="Version 0.1.0">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/platform-Windows%2011-0078D4" alt="Windows 11">
  <img src="https://img.shields.io/badge/headset-MCHOSE%20V9%20Pro-333333" alt="MCHOSE V9 Pro">
</p>

**Language:** English | [Português (Brasil)](README.pt-BR.md)

An unofficial battery monitor for the **MCHOSE V9 Pro**. It reads the charge through the **2.4 GHz USB receiver** (or the USB cable) and shows the percentage in the Windows notification area, without M HUB.

## Features

- Shows the percentage with a large, high-contrast number in two styles: filled battery or battery outline.
- Colors the icon by level (green, amber, red) and animates it while charging.
- Indicates charging, full, asleep, and disconnected states.
- Sends low-battery notifications (default: 20%; critical: 10%).
- Rediscovers the headset and can start with Windows.
- Interface in Portuguese (default), English, and Spanish; the choice is saved.
- Includes a HID diagnostic tool that prints the raw reply.

The supported setup is the **V9 Pro over its 2.4 GHz receiver**. Bluetooth does not expose this HID collection. The USB cable path uses the same receiver/interface and is also covered.

## How it works

The V9 Pro is a USB composite device. Interface 0 exposes several HID collections; the battery one is:

| Item | Value |
| --- | --- |
| VID:PID | `291D:385D` |
| Interface | 0 |
| Collection | `Col05` — Usage Page `FF90`, Usage `0001` |
| Report | ID `0x55`, 64 bytes |
| Command | `55 65 01` + zeros up to 64 bytes |
| Reply | `55 65 <percent> <status> ...` |

Status values observed in M HUB:

| Value | Meaning |
| --- | --- |
| `2` | Discharging |
| `3` | Charging |
| `4` | Fully charged |
| `26` | Asleep |

The app sends the battery command every 5 seconds and reads the reply on the same handle. It does not change configuration, EQ, firmware, or any device register.

> [!NOTE]
> Reading was verified on hardware on 2026-12-12 with the 2.4 GHz receiver, Windows 11, and M HUB running: reply `55 65 46 02`, i.e. **70% discharging**. If M HUB holds the interface and reading fails, close it and use **Refresh now**.

## Requirements

- Windows 11.
- MCHOSE V9 Pro powered on, with the 2.4 GHz receiver connected (recommended) or the USB cable.
- Python 3.10 or newer to run from source or build the package.
- `vendor/hidapi.dll`, included in this repository.

No .NET SDK or native extension compiler is required.

## Install and run

1. Open PowerShell in the project root.
2. Create the environment and install dependencies:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Turn on the headset and connect the 2.4 GHz receiver.
4. Run the diagnostic:

   ```powershell
   .\diagnostics.bat
   ```

   If it shows `BATTERY: NN%`, save the collection to speed up future startup:

   ```powershell
   .\diagnostics.bat --save
   ```

5. Start the tray monitor:

   ```powershell
   .\start-monitor.bat
   ```

Windows may place the icon in the hidden notification area; click the `^` arrow next to the clock.

## Build the portable package

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-build.txt
.\build.bat
```

The build produces `dist\V9ProTray-portable.zip`. Extract it and run `V9ProTray.exe`; keep the whole folder together because it contains the Python runtime, `hidapi.dll`, and its license.

## Privacy and data

- No telemetry and no network requests.
- Reads only the HID battery reply; the only write is the `55 65 01` query.
- Preferences live in `%LOCALAPPDATA%\V9ProTray\settings.json`.
- Optional startup command in `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
- No passwords, tokens, or credentials are stored.

## Tray menu

Right-click the icon:

- **Refresh now**: search for the headset again.
- **Alert at**: 10%, 15%, 20%, 25%, or 30% (default: 20%; critical: 10%).
- **Start with Windows**: toggle startup for the current user.
- **Language**: Portuguese (default), English, or Spanish.
- **Icon style**: filled battery or battery outline.
- **Exit**: stop the monitor.

Alerts reset when charging starts, when the battery is full, or when the charge rises at least 5 points above the threshold.

## Diagnostics

`diagnostics.bat` accepts:

| Command | Purpose |
| --- | --- |
| `.\diagnostics.bat` | Test the battery collection and print the raw reply |
| `.\diagnostics.bat --save` | Save the collection that replied |
| `.\diagnostics.bat --json` | JSON output |
| `.\diagnostics.bat --watch` | Watch changes continuously; `Ctrl+C` stops |
| `.\diagnostics.bat --timeout-ms 2000` | Wait longer for a reply |

## Troubleshooting

- **No collection found**: check the 2.4 GHz receiver and that the headset is on. Bluetooth is not supported.
- **Collection found, but no reply**: wake the headset, close M HUB, and run `--watch`.
- **Icon missing**: check the hidden notification area.
- **A `.bat` file does not start**: confirm `.venv\Scripts\python.exe` and `pythonw.exe` exist.
- **Percentage does not change**: the headset sleeps after a while; it answers again when powered on/moved. The last reading stays visible in gray.

## Project layout

- `v9protray/protocol.py`: HID IDs, `55 65 01` command, reply parsing.
- `v9protray/discovery.py` and `reader.py`: discovery, polling, reconnection.
- `v9protray/tray.py`: icon, menu, animation, alerts.
- `v9protray/settings.py`: preferences and Windows startup.
- `probe.py`: diagnostic tool.
- `vendor/hidapi.dll`: HID library for Windows.
- `diagnostics.bat`, `start-monitor.bat`, and `build.bat`: shortcuts and packaging.

## Credits and references

- [aipno/mchose-linux — `docs/HEADSET.md`](https://github.com/aipno/mchose-linux/blob/main/docs/HEADSET.md) — C-Media BLK protocol documentation for the V9 Pro: `0x65` command, battery reply, status values, and `0x55`/`0xAA` report layout. Primary protocol reference.
- [Darlingyuann/MCHOSE-Battery-Tray](https://github.com/Darlingyuann/MCHOSE-Battery-Tray) — independent confirmation of the V9 Pro `FF90:0001` collection and the Windows `0x55` report.
- [Sapd/HeadsetControl](https://github.com/Sapd/HeadsetControl) — C-Media BLK family implementation for other MCHOSE headsets, used as cross-reference.
- [pyhidapi (`hid`)](https://github.com/apmorton/pyhidapi) and [hidapi](https://github.com/libusb/hidapi) — HID access and the Windows DLL.
- [pystray](https://github.com/moses-palmer/pystray) and [Pillow](https://python-pillow.org/) — tray icon and drawing.

Unofficial project, not affiliated with MCHOSE. MCHOSE, M HUB, and V9 Pro belong to their respective owners.
