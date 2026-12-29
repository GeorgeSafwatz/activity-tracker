from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True, slots=True)
class Activity:
    id: int
    title: str
    category_id: int
    category_name: str
    category_color: str
    duration_seconds: int
    activity_date: date
    note: str
    source: str  # "manual" or "timer"
    created_at: datetime


@dataclass(frozen=True, slots=True)
class CategoryBreakdown:
    category_id: int
    category_name: str
    category_color: str
    total_seconds: int
    percentage: float
    activity_count: int


@dataclass(frozen=True, slots=True)
class DailySummary:
    target_date: date
    total_seconds: int
    previous_day_seconds: int
    activity_count: int
    top_category: CategoryBreakdown | None
    breakdowns: list[CategoryBreakdown]
    insight: str