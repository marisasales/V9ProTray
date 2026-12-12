"""Leitura periódica da bateria com reconexão automática."""

import threading
import time
from dataclasses import dataclass

from .discovery import Candidate, enumerate_candidates, find_battery_device, probe_candidate
from .hidapi_loader import hid
from .protocol import POLL_INTERVAL, BatteryReport, request_battery

MAX_FAILURES = 3
RETRY_SECONDS = 2.0


@dataclass
class BatteryStatus:
    percent: int | None = None
    charging: bool = False
    full: bool = False
    asleep: bool = False
    updated_at: float | None = None
    connected: bool = False
    device: str = ""
    last_error: str = ""
    raw_status: int | None = None

    @property
    def age(self) -> float | None:
        return None if self.updated_at is None else time.time() - self.updated_at


class BatteryReader:
    """Um único handle HID e um único thread, com polling do comando 0x65."""

    def __init__(self, saved_path: bytes | None = None, on_update=None):
        self.saved_path = saved_path
        self.on_update = on_update
        self.status = BatteryStatus()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._rediscover = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is None:
            self._stop.clear()
            self._thread = threading.Thread(
                target=self._run, daemon=True, name="v9-hid-reader"
            )
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None

    def rediscover(self) -> None:
        self._rediscover.set()

    def _publish(self, **changes) -> None:
        with self._lock:
            for key, value in changes.items():
                setattr(self.status, key, value)
            snapshot = BatteryStatus(**self.status.__dict__)
        if self.on_update:
            self.on_update(snapshot)

    def snapshot(self) -> BatteryStatus:
        with self._lock:
            return BatteryStatus(**self.status.__dict__)

    def _open_saved(self):
        if not self.saved_path:
            return None
        for candidate in enumerate_candidates():
            if candidate.path != self.saved_path:
                continue
            result = probe_candidate(candidate, timeout_ms=800)
            if result.usable and result.battery is not None:
                return candidate, result.battery
            break
        return None

    def _discover(self):
        found = self._open_saved()
        return found or self._discover_all()

    @staticmethod
    def _discover_all():
        result = find_battery_device(timeout_ms=1000)
        if result is None or result.battery is None:
            return None
        return result.candidate, result.battery

    def _run(self) -> None:
        while not self._stop.is_set():
            self._rediscover.clear()
            self._publish(connected=False, asleep=False, last_error="")
            found = self._discover()
            if found is None:
                self._publish(
                    last_error="Fone não encontrado no receptor 2,4 GHz."
                )
                if self._stop.wait(RETRY_SECONDS):
                    return
                continue

            candidate, battery = found
            self.saved_path = candidate.path
            if not battery.asleep:
                self._apply(battery, self._mode_name(candidate))
            try:
                self._stream(candidate)
            except Exception as exc:
                self._publish(connected=False, last_error=str(exc))
            if not self._stop.is_set():
                if self._stop.wait(0.5):
                    return

    def _stream(self, candidate: Candidate) -> None:
        device = hid.Device(path=candidate.path)
        failures = 0
        try:
            while not self._stop.is_set() and not self._rediscover.is_set():
                try:
                    report, _raw = request_battery(device)
                except Exception as exc:
                    self._publish(connected=False, last_error=str(exc))
                    return

                if report is None:
                    failures += 1
                    if failures >= MAX_FAILURES:
                        self._publish(
                            connected=False,
                            asleep=False,
                            last_error="O fone parou de responder; procurando novamente.",
                        )
                        return
                else:
                    failures = 0
                    if report.asleep:
                        self._publish(
                            connected=False,
                            asleep=True,
                            charging=False,
                            full=False,
                            last_error="",
                        )
                    else:
                        self._apply(report, self._mode_name(candidate))

                if self._stop.wait(POLL_INTERVAL):
                    return
        finally:
            try:
                device.close()
            except Exception:
                pass

    def _apply(self, battery: BatteryReport, label: str) -> None:
        self._publish(
            percent=battery.percent,
            charging=battery.charging,
            full=battery.full,
            asleep=False,
            updated_at=time.time(),
            connected=True,
            device=label,
            last_error="",
            raw_status=battery.raw_status,
        )

    @staticmethod
    def _mode_name(candidate: Candidate) -> str:
        return candidate.product.strip() or "MCHOSE V9 PRO"
