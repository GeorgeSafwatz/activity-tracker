from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.config import TIMER_STATE_FILE

logger = logging.getLogger("daytracker.timer")


@dataclass(slots=True)
class ActiveTimerState:
    title: str
    category_id: int
    note: str
    started_at: datetime | None  # None when paused
    accumulated_seconds: int
    is_paused: bool


class TimerService:
    """Manages Start / Pause / Resume / Stop state with disk persistence."""

    def __init__(self, state_file: Path = TIMER_STATE_FILE) -> None:
        self._state_file = state_file
        self._state: ActiveTimerState | None = self._load_state()

    @property
    def state(self) -> ActiveTimerState | None:
        return self._state

    @property
    def is_running(self) -> bool:
        return self._state is not None and not self._state.is_paused

    @property
    def is_active(self) -> bool:
        return self._state is not None

    def start(self, title: str, category_id: int, note: str = "") -> ActiveTimerState:
        self._state = ActiveTimerState(
            title=title.strip() or "Untitled Activity",
            category_id=category_id,
            note=note.strip(),
            started_at=datetime.now(),
            accumulated_seconds=0,
            is_paused=False,
        )
        self._save_state()
        return self._state

    def pause(self) -> None:
        if self._state is None or self._state.is_paused:
            return
        self._state.accumulated_seconds = self.elapsed_seconds()
        self._state.started_at = None
        self._state.is_paused = True
        self._save_state()

    def resume(self) -> None:
        if self._state is None or not self._state.is_paused:
            return
        self._state.started_at = datetime.now()
        self._state.is_paused = False
        self._save_state()

    def elapsed_seconds(self) -> int:
        if self._state is None:
            return 0
        total = self._state.accumulated_seconds
        if not self._state.is_paused and self._state.started_at is not None:
            delta = (datetime.now() - self._state.started_at).total_seconds()
            total += max(int(delta), 0)
        return total

    def stop_and_clear(self) -> tuple[ActiveTimerState, int] | None:
        if self._state is None:
            return None
        final_state = self._state
        total_seconds = self.elapsed_seconds()
        self.discard()
        return final_state, total_seconds

    def discard(self) -> None:
        self._state = None
        if self._state_file.exists():
            try:
                self._state_file.unlink()
            except OSError as exc:
                logger.warning("Could not remove timer state file: %s", exc)

    def _save_state(self) -> None:
        if self._state is None:
            return
        payload = {
            "title": self._state.title,
            "category_id": self._state.category_id,
            "note": self._state.note,
            "started_at": self._state.started_at.isoformat() if self._state.started_at else None,
            "accumulated_seconds": self._state.accumulated_seconds, 
            "is_paused": self._state.is_paused,
        }
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        self._state_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _load_state(self) -> ActiveTimerState | None:
        if not self._state_file.exists():
            return None
        try:
            raw = json.loads(self._state_file.read_text(encoding="utf-8"))
            started_raw = raw.get("started_at")
            return ActiveTimerState(
                title=str(raw["title"]),
                category_id=int(raw["category_id"]),
                note=str(raw.get("note", "")),
                started_at=datetime.fromisoformat(started_raw) if started_raw else None,
                accumulated_seconds=int(raw.get("accumulated_seconds", 0)),
                is_paused=bool(raw.get("is_paused", False)),
            )
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            logger.warning("Failed to load persisted timer state: %s", exc)
            return None