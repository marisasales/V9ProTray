"""Configurações persistidas e inicialização automática no Windows."""

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from .i18n import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES

APP_NAME = "V9ProTray"

ICON_STYLES = ("battery", "outline")
DEFAULT_ICON_STYLE = "battery"
LEGACY_ICON_STYLES = {"percent": "outline"}


@dataclass
class Settings:
    alert_percent: int = 20
    critical_percent: int = 10
    last_percent: int | None = None
    last_read_at: str | None = None
    device_path_hex: str | None = None
    language: str = DEFAULT_LANGUAGE
    icon_style: str = DEFAULT_ICON_STYLE

    @property
    def device_path(self) -> bytes | None:
        if not self.device_path_hex:
            return None
        try:
            return bytes.fromhex(self.device_path_hex)
        except ValueError:
            return None

    @device_path.setter
    def device_path(self, value: bytes | None) -> None:
        self.device_path_hex = value.hex() if value else None


def _local_app_data() -> Path:
    root = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(root)


def settings_path() -> Path:
    return _local_app_data() / APP_NAME / "settings.json"


def load_settings() -> Settings:
    try:
        data = json.loads(settings_path().read_text(encoding="utf-8"))
        values = {k: v for k, v in data.items() if k in Settings.__annotations__}
        language = values.get("language")
        if not isinstance(language, str) or language not in SUPPORTED_LANGUAGES:
            values["language"] = DEFAULT_LANGUAGE
        icon_style = values.get("icon_style")
        if isinstance(icon_style, str):
            icon_style = LEGACY_ICON_STYLES.get(icon_style, icon_style)
        if not isinstance(icon_style, str) or icon_style not in ICON_STYLES:
            values["icon_style"] = DEFAULT_ICON_STYLE
        else:
            values["icon_style"] = icon_style
        return Settings(**values)
    except (OSError, ValueError, TypeError):
        return Settings()


def save_settings(settings: Settings) -> None:
    path = settings_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")
    except OSError:
        pass


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def get_start_with_windows() -> bool:
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return bool(winreg.QueryValueEx(key, APP_NAME)[0])
    except OSError:
        return False


def _startup_command(executable: str, frozen: bool, script: Path) -> str:
    if frozen:
        return f'"{executable}"'
    return f'"{executable}" "{script}"'


def set_start_with_windows(enabled: bool) -> None:
    try:
        import sys
        import winreg

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            if enabled:
                script = Path(__file__).resolve().parents[1] / "run_tray.py"
                command = _startup_command(
                    sys.executable,
                    getattr(sys, "frozen", False),
                    script,
                )
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, command)
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
    except OSError:
        pass
