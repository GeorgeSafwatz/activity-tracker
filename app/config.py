from __future__ import annotations

import os
from pathlib import Path
from typing import Final

APP_NAME: Final[str] = "DayTracker"
SCHEMA_VERSION: Final[int] = 1


def get_app_data_dir() -> Path:
    """Return the platform-appropriate user data directory and ensure it exists."""
    base = os.getenv("APPDATA")
    root = Path(base) if base else Path.home() / ".local" / "share"
    data_dir = root / APP_NAME
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


DATA_DIR: Final[Path] = get_app_data_dir()
DB_PATH: Final[Path] = DATA_DIR / "daytracker.db"
LOG_DIR: Final[Path] = DATA_DIR / "logs"
LOG_FILE: Final[Path] = LOG_DIR / "app.log"
TIMER_STATE_FILE: Final[Path] = DATA_DIR / "active_timer.json"
SETTINGS_FILE: Final[Path] = DATA_DIR / "settings.json"

DEFAULT_CATEGORIES: Final[tuple[tuple[str, str], ...]] = (
    ("Study", "#3B82F6"),           # Blue
    ("Workout", "#10B981"),         # Emerald
    ("Watching Videos", "#F59E0B"), # Amber
    ("Work", "#6366F1"),            # Indigo
    ("Personal", "#A855F7"),        # Purple
    ("Other", "#64748B"),           # Slate
)