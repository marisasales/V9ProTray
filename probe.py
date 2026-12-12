"""Diagnose the MCHOSE V9 Pro battery HID collection."""

import argparse
import datetime as dt
import json
import sys
import time

from v9protray.discovery import enumerate_candidates, probe_candidate
from v9protray.hidapi_loader import hid
from v9protray.protocol import BatteryReport, request_battery
from v9protray.settings import load_settings, save_settings


def watch(candidates, timeout_ms: int = 1000) -> int:
    target = next((c for c in candidates if c.battery_channel), None)
    if target is None and candidates:
        target = candidates[0]
    if target is None:
        print("No MCHOSE V9 Pro battery collection found (Usage Page FF90).")
        return 1
    print(f"Watching: {target.label}")
    print("Turn the headset on/off, charge it, or put it to sleep. Ctrl+C stops.")
    last = None
    device = hid.Device(path=target.path)
    try:
        while True:
            report, raw = request_battery(device, timeout_ms=timeout_ms)
            key = (
                report.percent if report else None,
                report.raw_status if report else None,
                report.asleep if report else None,
            )
            if key != last:
                last = key
                stamp = dt.datetime.now().strftime("%H:%M:%S")
                if report is None:
                    value = f"no reply (last bytes: {raw[:8].hex(' ')})"
                else:
                    value = (
                        f"{report.percent}% status={report.raw_status} "
                        f"charging={report.charging} asleep={report.asleep}"
                    )
                print(f"{stamp} {value}", flush=True)
            time.sleep(2)
    except KeyboardInterrupt:
        return 0
    finally:
        device.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=1000,
        help="how long to wait for each battery reply (default: 1000)",
    )
    parser.add_argument(
        "--save",
        action="store_true",
        help="save the working collection for the tray app",
    )
    parser.add_argument("--json", action="store_true", help="print JSON output")
    parser.add_argument(
        "--watch",
        action="store_true",
        help="watch the battery collection continuously (Ctrl+C to stop)",
    )
    args = parser.parse_args()

    candidates = enumerate_candidates()
    if not candidates:
        print("No HID collection with VID 291D / Usage Page FF90 found.")
        print("Check that the 2.4 GHz receiver is connected and the headset is on.")
        print("Bluetooth mode is not supported; use the 2.4 GHz receiver or USB cable.")
        return 1

    if args.watch:
        return watch(candidates, timeout_ms=args.timeout_ms)

    results = []
    for index, candidate in enumerate(candidates, 1):
        if not args.json:
            print(f"\n[{index}] {candidate.label}")
            print(
                f"    usage={candidate.usage:04X} fw={candidate.release / 256:.2f} "
                f"battery_channel={'yes' if candidate.battery_channel else 'no'}"
            )
        result = probe_candidate(candidate, timeout_ms=args.timeout_ms)
        results.append(result)
        if args.json:
            continue
        if result.open_error:
            print(f"    open error: {result.open_error}")
        if result.read_error:
            print(f"    read error: {result.read_error}")
        if result.battery:
            b = result.battery
            print(
                f"    BATTERY: {b.percent}% status={b.raw_status} "
                f"charging={b.charging} full={b.full} asleep={b.asleep}"
            )
        elif result.raw_reply:
            print(f"    unexpected reply: {result.raw_reply.hex(' ')}")

    usable = [r for r in results if r.usable]
    if args.json:
        print(
            json.dumps(
                [
                    {
                        "path": r.candidate.path.hex(),
                        "pid": r.candidate.product_id,
                        "product": r.candidate.product,
                        "battery_channel": r.candidate.battery_channel,
                        "battery": (
                            {
                                "percent": r.battery.percent,
                                "status": r.battery.raw_status,
                                "charging": r.battery.charging,
                                "full": r.battery.full,
                                "asleep": r.battery.asleep,
                            }
                            if r.battery
                            else None
                        ),
                        "raw_reply": r.raw_reply.hex(),
                        "usable": r.usable,
                        "error": r.open_error or r.read_error,
                    }
                    for r in results
                ],
                indent=2,
                ensure_ascii=False,
            )
        )
    else:
        print("\n=== Result ===")
        if usable:
            for r in usable:
                print(f"OK: {r.candidate.label}")
        else:
            print("No collection returned a valid battery reply.")
            print("Wake the headset and try again; the official M HUB may hold the HID handle.")

    if args.save and usable:
        settings = load_settings()
        settings.device_path = usable[0].candidate.path
        save_settings(settings)
        print("Collection saved to settings.json")

    return 0 if usable else 2


if __name__ == "__main__":
    sys.exit(main())
