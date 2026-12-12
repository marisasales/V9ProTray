"""Carrega a DLL do hidapi antes de importar o wrapper Python."""

import ctypes
import os
import sys
from pathlib import Path


def _vendor_dir() -> Path:
    roots = [Path(__file__).resolve().parents[1]]
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        roots.insert(0, Path(bundle))
    for root in roots:
        candidate = root / "vendor"
        if (candidate / "hidapi.dll").exists():
            return candidate
    return roots[0] / "vendor"


VENDOR_DIR = _vendor_dir()
DLL = VENDOR_DIR / "hidapi.dll"

if sys.platform == "win32":
    if not DLL.exists():
        raise FileNotFoundError(f"DLL do hidapi ausente: {DLL}")
    os.add_dll_directory(str(VENDOR_DIR))
    ctypes.WinDLL(str(DLL))

import hid  # noqa: E402

__all__ = ["hid"]
