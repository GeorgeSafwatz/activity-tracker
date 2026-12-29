from __future__ import annotations

from datetime import date, timedelta


def format_duration(total_seconds: int) -> str:
    """Format seconds into a compact human-readable string (e.g., '1h 25m', '40m')."""
    if total_seconds < 0:
        total_seconds = 0

    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    if hours > 0 and minutes > 0:
        return f"{hours}h {minutes}m"
    if hours > 0:
        return f"{hours}h"
    if minutes > 0:
        return f"{minutes}m"
    return f"{seconds}s"


def format_clock(total_seconds: int) -> str:
    """Format seconds as HH:MM:SS for the live timer display."""
    if total_seconds < 0:
        total_seconds = 0
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def last_n_days_range(n: int, end: date | None = None) -> tuple[date, date]:
    """Return inclusive (start_date, end_date) covering the last n days."""
    end_date = end or date.today()
    start_date = end_date - timedelta(days=max(n - 1, 0))
    return start_date, end_date


def current_month_range(ref: date | None = None) -> tuple[date, date]:
    """Return inclusive (first_day, ref_date) for the current month."""
    target = ref or date.today()
    return target.replace(day=1), target