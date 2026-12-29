from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from app.data.activity_repo import ActivityRepository
from app.models.activity import Activity, CategoryBreakdown, DailySummary
from app.utils.time_helpers import format_duration


class AnalyticsService:
    """Computes daily/weekly summaries, trends, and plain-English insights."""

    def __init__(self, activity_repo: ActivityRepository) -> None:
        self._activities = activity_repo

    def get_daily_summary(self, target_date: date) -> DailySummary:
        activities = self._activities.get_by_date(target_date)
        previous_activities = self._activities.get_by_date(target_date - timedelta(days=1))

        total_seconds = sum(a.duration_seconds for a in activities)
        previous_seconds = sum(a.duration_seconds for a in previous_activities)
        breakdowns = self._build_breakdowns(activities, total_seconds)
        top_category = breakdowns[0] if breakdowns else None
        insight = self._build_daily_insight(
            target_date=target_date,
            total_seconds=total_seconds,
            previous_seconds=previous_seconds,
            top_category=top_category,
        )

        return DailySummary(
            target_date=target_date,
            total_seconds=total_seconds,
            previous_day_seconds=previous_seconds,
            activity_count=len(activities),
            top_category=top_category,
            breakdowns=breakdowns,
            insight=insight,
        )

    def get_range_breakdowns(
        self,
        start_date: date,
        end_date: date,
        category_id: int | None = None,
    ) -> list[CategoryBreakdown]:
        activities = self._activities.get_in_range(
            start_date=start_date,
            end_date=end_date,
            category_id=category_id,
        )
        total_seconds = sum(a.duration_seconds for a in activities)
        return self._build_breakdowns(activities, total_seconds)

    def get_daily_totals(
        self,
        start_date: date,
        end_date: date,
        category_id: int | None = None,
    ) -> list[tuple[date, int]]:
        """Return (date, total_seconds) for every calendar day in the range."""
        activities = self._activities.get_in_range(
            start_date=start_date,
            end_date=end_date,
            category_id=category_id,
        )
        totals_by_day: dict[date, int] = defaultdict(int)
        for act in activities:
            totals_by_day[act.activity_date] += act.duration_seconds

        results: list[tuple[date, int]] = []
        current = start_date
        while current <= end_date:
            results.append((current, totals_by_day.get(current, 0)))
            current += timedelta(days=1)
        return results

    @staticmethod
    def _build_breakdowns(
        activities: list[Activity],
        total_seconds: int,
    ) -> list[CategoryBreakdown]:
        if not activities or total_seconds <= 0:
            return []

        grouped: dict[int, tuple[str, str, int, int]] = {}
        for act in activities:
            if act.category_id in grouped:
                name, color, secs, count = grouped[act.category_id]
                grouped[act.category_id] = (name, color, secs + act.duration_seconds, count + 1)
            else:
                grouped[act.category_id] = (
                    act.category_name,
                    act.category_color,
                    act.duration_seconds,
                    1,
                )

        breakdowns = [
            CategoryBreakdown(
                category_id=cat_id,
                category_name=name,
                category_color=color,
                total_seconds=secs,
                percentage=round((secs / total_seconds) * 100, 1),
                activity_count=count,
            )
            for cat_id, (name, color, secs, count) in grouped.items()
        ]
        breakdowns.sort(key=lambda b: b.total_seconds, reverse=True)
        return breakdowns
 
    @staticmethod
    def _build_daily_insight(
        target_date: date,
        total_seconds: int,
        previous_seconds: int,
        top_category: CategoryBreakdown | None,
    ) -> str:
        is_today = target_date == date.today()
        label = "Today" if is_today else target_date.strftime("%b %d")

        if total_seconds == 0 or top_category is None:
            return f"No activities logged for {label.lower()} yet. Start a timer or add your first entry."

        base = (
            f"{label}: {top_category.category_name} took "
            f"{top_category.percentage:.0f}% of your day ({format_duration(top_category.total_seconds)})."
        )

        if previous_seconds == 0:
            return base

        diff = total_seconds - previous_seconds
        if abs(diff) < 60:
            return f"{base} Roughly the same total time as the day before."

        direction = "more" if diff > 0 else "less"
        return f"{base} That's {format_duration(abs(diff))} {direction} than the day before."