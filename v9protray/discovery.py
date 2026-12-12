"""Enumeração e teste da coleção HID de bateria do MCHOSE V9 Pro."""

import time
from dataclasses import dataclass, field

from .hidapi_loader import hid
from .protocol import (
    BATTERY_USAGE,
    BATTERY_USAGE_PAGE,
    V9_PRODUCT_IDS,
    VENDOR_ID,
    BatteryReport,
    declares_battery_collection,
    request_battery,
)


@dataclass
class Candidate:
    path: bytes
    product_id: int
    product: str
    usage_page: int
    usage: int
    interface: int
    release: int
    battery_channel: bool = False
    v9_pid: bool = False

    @property
    def label(self) -> str:
        path = (
            self.path.decode("utf-8", "replace")
            if isinstance(self.path, bytes)
            else str(self.path)
        )
        return (
            f"PID {self.product_id:04X} | iface {self.interface} | "
            f"page {self.usage_page:04X} | {self.product!r} | {path}"
        )

    @property
    def score(self) -> int:
        return (4 if self.battery_channel else 0) + (2 if self.v9_pid else 0)


@dataclass
class ProbeResult:
    candidate: Candidate
    open_error: str | None = None
    read_error: str | None = None
    battery: BatteryReport | None = None
    raw_reply: bytes = b""

    @property
    def usable(self) -> bool:
        return self.battery is not None


def enumerate_candidates() -> list[Candidate]:
    out: list[Candidate] = []
    for info in hid.enumerate(VENDOR_ID, 0):
        path = info.get("path")
        if not path:
            continue
        usage_page = info.get("usage_page") or 0
        usage = info.get("usage") or 0
        # A coleção FF90:0001 é a única que responde ao comando 0x65.
        if usage_page != BATTERY_USAGE_PAGE or usage != BATTERY_USAGE:
            continue
        interface = info.get("interface_number")
        candidate = Candidate(
            path=path,
            product_id=info.get("product_id") or 0,
            product=info.get("product_string") or "",
            usage_page=usage_page,
            usage=usage,
            interface=-1 if interface is None else interface,
            release=info.get("release_number") or 0,
            v9_pid=(info.get("product_id") or 0) in V9_PRODUCT_IDS,
        )
        try:
            with hid.Device(path=path) as device:
                candidate.battery_channel = declares_battery_collection(
                    device.get_report_descriptor()
                )
        except Exception:
            pass
        out.append(candidate)
    return sorted(out, key=lambda c: (-c.score, c.product_id, c.interface))


def probe_candidate(candidate: Candidate, timeout_ms: int = 1000) -> ProbeResult:
    result = ProbeResult(candidate=candidate)
    try:
        device = hid.Device(path=candidate.path)
    except Exception as exc:
        result.open_error = str(exc)
        return result

    try:
        report, raw = request_battery(device, timeout_ms=timeout_ms)
        result.battery = report
        result.raw_reply = raw
    except Exception as exc:
        result.read_error = str(exc)
    finally:
        try:
            device.close()
        except Exception:
            pass
    return result


def find_battery_device(timeout_ms: int = 1000) -> ProbeResult | None:
    best: ProbeResult | None = None
    for candidate in enumerate_candidates():
        result = probe_candidate(candidate, timeout_ms=timeout_ms)
        if result.usable:
            return result
        if best is None and result.raw_reply:
            best = result
    return best


def wait_for_device(interval: float = 2.0) -> None:
    time.sleep(interval)
