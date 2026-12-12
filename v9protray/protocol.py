"""Protocolo HID do MCHOSE V9 Pro (família C-Media BLK).

Validado no hardware em 2026-12-12: VID 291D / PID 385D, interface 0,
coleção Col05 (Usage Page FF90, Usage 0001), receptor 2,4 GHz, Windows 11.

O comando de bateria é um output report de 64 bytes:

    55 65 01 00 ... 00

A resposta chega no mesmo handle como input report:

    55 65 <porcentagem> <status> ...

Status observados no M HUB: 2 = descarregando, 3 = carregando,
4 = carregado, 26 = dormindo.
"""

import time
from dataclasses import dataclass

VENDOR_ID = 0x291D
V9_PRODUCT_IDS = {0x385D}

BATTERY_USAGE_PAGE = 0xFF90
BATTERY_USAGE = 0x0001
REPORT_ID = 0x55
REPORT_LEN = 64

BATTERY_COMMAND = 0x65
BATTERY_REQUEST = bytes([REPORT_ID, BATTERY_COMMAND, 0x01]) + bytes(REPORT_LEN - 3)

STATUS_DISCHARGING = 2
STATUS_CHARGING = 3
STATUS_FULL = 4
STATUS_ASLEEP = 26

POLL_INTERVAL = 5.0
READ_TIMEOUT_MS = 1000


@dataclass(frozen=True)
class BatteryReport:
    percent: int
    charging: bool
    full: bool
    asleep: bool
    raw_status: int

    @classmethod
    def from_report(cls, data: bytes) -> "BatteryReport | None":
        if len(data) < 4 or data[0] != REPORT_ID:
            return None
        if data[1] != BATTERY_COMMAND:
            return None
        raw_percent = data[2]
        raw_status = data[3]
        # 0x00-0x64 são porcentagens válidas. Valores maiores indicam
        # resposta inválida ou de outro comando.
        if raw_percent > 100:
            return None
        return cls(
            percent=raw_percent,
            charging=raw_status in (STATUS_CHARGING, STATUS_FULL),
            full=raw_status == STATUS_FULL,
            asleep=raw_status == STATUS_ASLEEP,
            raw_status=raw_status,
        )


def declares_battery_collection(descriptor: bytes) -> bool:
    """Detecta Usage Page FF90 e report ID 0x55 no descritor HID."""
    usage_page = None
    report_id = None
    i = 0
    while i < len(descriptor):
        prefix = descriptor[i]
        if prefix == 0xFE:  # item longo
            if i + 1 >= len(descriptor):
                break
            i += 3 + descriptor[i + 1]
            continue
        size = {0: 0, 1: 1, 2: 2, 3: 4}[prefix & 0x03]
        if i + 1 + size > len(descriptor):
            break
        value = int.from_bytes(descriptor[i + 1:i + 1 + size], "little") if size else 0
        tag = prefix & 0xFC
        if tag == 0x04:  # Usage Page
            usage_page = value
        elif tag == 0x84:  # Report ID
            report_id = value
        if usage_page == BATTERY_USAGE_PAGE and report_id == REPORT_ID:
            return True
        i += 1 + size
    return False


def request_battery(
    device,
    timeout_ms: int = READ_TIMEOUT_MS,
) -> tuple[BatteryReport | None, bytes]:
    """Envia o comando de bateria e lê até a resposta correspondente."""
    device.write(BATTERY_REQUEST)
    deadline = time.monotonic() + timeout_ms / 1000
    last = b""
    while time.monotonic() < deadline:
        left = max(1, int((deadline - time.monotonic()) * 1000))
        data = device.read(REPORT_LEN, timeout=min(left, 100))
        if not data:
            continue
        last = data
        report = BatteryReport.from_report(data)
        if report is not None:
            return report, data
    return None, last
