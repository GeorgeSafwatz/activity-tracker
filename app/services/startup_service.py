from __future__ import annotations

import json
import logging
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from app.config import APP_NAME, SETTINGS_FILE

logger = logging.getLogger("daytracker.startup")

_RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


@dataclass(slots=True)
class AppSettings:
    theme: str = "system"  # "system" | "dark" | "light"
    launch_on_startup: bool = True


class StartupService:
    """Manages user preferences and Windows startup registration."""

    def __init__(self, settings_file: Path = SETTINGS_FILE) -> None:
        self._settings_file = settings_file
        self._settings = self._load()

    @property
    def settings(self) -> AppSettings:
        return self._settings

    def set_theme(self, theme: str) -> None:
        if theme not in ("system", "dark", "light"):
            return
        self._settings.theme = theme
        self._save()

    def set_launch_on_startup(self, enabled: bool) -> bool:
        """Persist preference and update Windows Registry when on Windows."""
        self._settings.launch_on_startup = enabled
        self._save()
        return self.apply_windows_startup(enabled)

    def apply_windows_startup(self, enabled: bool) -> bool:
        """Add or remove DayTracker from HKCU Run registry key."""
        if sys.platform != "win32":
            logger.info("Skipping Windows startup registration on platform: %s", sys.platform)
            return False

        import winreg

        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                _RUN_KEY_PATH,
                0,
                winreg.KEY_SET_VALUE,
            ) as key:
                if enabled:
                    command = self._get_launch_command()
                    winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, command)
                    logger.info("Registered Windows startup command: %s", command)
                else:
                    try:
                        winreg.DeleteValue(key, APP_NAME)
                        logger.info("Removed Windows startup registration.")
                    except FileNotFoundError:
                        pass
            return True
        except OSError as exc:
            logger.error("Failed to update Windows startup key: %s", exc)
            return False

    @staticmethod
    def _get_launch_command() -> str:
        # When packaged with PyInstaller, sys.executable is DayTracker.exe
        if getattr(sys, "frozen", False):
            return f'"{sys.executable}"'
        main_py = Path(__file__).resolve().parents[2] / "main.py"
        return f'"{sys.executable}" "{main_py}"'

    def _load(self) -> AppSettings:
        if not self._settings_file.exists():
            return AppSettings()
        try:
            raw = json.loads(self._settings_file.read_text(encoding="utf-8")) 
            theme = str(raw.get("theme", "system"))
            if theme not in ("system", "dark", "light"):
                theme = "system"
            return AppSettings(
                theme=theme,
                launch_on_startup=bool(raw.get("launch_on_startup", True)),
            )
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("Failed to load settings, using defaults: %s", exc)
            return AppSettings()

    def _save(self) -> None:
        self._settings_file.parent.mkdir(parents=True, exist_ok=True)
        self._settings_file.write_text(
            json.dumps(asdict(self._settings), indent=2),
            encoding="utf-8",
        )