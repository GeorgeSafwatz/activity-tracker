from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from app.data.activity_repo import ActivityRepository
from app.data.category_repo import CategoryRepository
from app.models.activity import Activity
from app.models.category import Category


class ValidationError(ValueError):
    """Raised when user input fails business rules."""


class ActivityService:
    """Business logic for logging, editing, deleting, and exporting activities."""

    def __init__(
        self,
        activity_repo: ActivityRepository,
        category_repo: CategoryRepository,
    ) -> None:
        self._activities = activity_repo
        self._categories = category_repo

    # --- Categories ---

    def list_categories(self) -> list[Category]:
        return self._categories.get_all()

    def add_category(self, name: str, color: str) -> Category:
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Category name cannot be empty.")
        if len(clean_name) > 40:
            raise ValidationError("Category name must be 40 characters or fewer.")
        if self._categories.get_by_name(clean_name) is not None:
            raise ValidationError(f"Category '{clean_name}' already exists.")
        return self._categories.create(clean_name, color)

    def update_category(self, category_id: int, name: str, color: str) -> None:
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Category name cannot be empty.")
        existing = self._categories.get_by_name(clean_name)
        if existing is not None and existing.id != category_id:
            raise ValidationError(f"Category '{clean_name}' already exists.")
        self._categories.update(category_id, clean_name, color)

    def delete_category(self, category_id: int) -> bool:
        """Returns False if the category is still used by existing activities."""
        return self._categories.delete(category_id)

    # --- Activities ---

    def log_activity(
        self,
        title: str,
        category_id: int,
        duration_seconds: int,
        activity_date: date | None = None,
        note: str = "",
        source: str = "manual",
    ) -> Activity:
        clean_title = title.strip()
        if not clean_title:
            raise ValidationError("Activity name cannot be empty.")
        if duration_seconds <= 0:
            raise ValidationError("Duration must be greater than 0.")
        if duration_seconds > 24 * 3600:
            raise ValidationError("A single activity cannot exceed 24 hours.")
        if self._categories.get_by_id(category_id) is None:
            raise ValidationError("Selected category does not exist.")
        if source not in ("manual", "timer"):
            raise ValidationError(f"Invalid activity source: {source}")

        return self._activities.create(
            title=clean_title,
            category_id=category_id,
            duration_seconds=duration_seconds,
            activity_date=activity_date or date.today(),
            note=note,
            source=source,
        )

    def update_activity(
        self,
        activity_id: int,
        title: str,
        category_id: int,
        duration_seconds: int,
        activity_date: date,
        note: str = "",
    ) -> None:
        clean_title = title.strip()
        if not clean_title:
            raise ValidationError("Activity name cannot be empty.")
        if duration_seconds <= 0:
            raise ValidationError("Duration must be greater than 0.")
        if duration_seconds > 24 * 3600:
            raise ValidationError("A single activity cannot exceed 24 hours.")
        if self._categories.get_by_id(category_id) is None:
            raise ValidationError("Selected category does not exist.")

        self._activities.update(
            activity_id=activity_id,
            title=clean_title,
            category_id=category_id,
            duration_seconds=duration_seconds,
            activity_date=activity_date,
            note=note,
        )

    def delete_activity(self, activity_id: int) -> bool:
        return self._activities.delete(activity_id)

    def get_by_date(self, target_date: date) -> list[Activity]:
        return self._activities.get_by_date(target_date)

    def get_in_range(
        self,
        start_date: date,
        end_date: date,
        category_id: int | None = None,
        search: str = "",
    ) -> list[Activity]:
        return self._activities.get_in_range(
            start_date=start_date,
            end_date=end_date,
            category_id=category_id,
            search=search,
        )

    # --- Export --- 

    def export_to_csv(self, output_path: Path) -> int:
        """Export all activities to a CSV file. Returns number of exported rows."""
        activities = self._activities.get_all()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                ["Date", "Title", "Category", "Duration (seconds)", "Duration (minutes)", "Source", "Note"]
            )
            for act in activities:
                writer.writerow(
                    [
                        act.activity_date.isoformat(),
                        act.title,
                        act.category_name,
                        act.duration_seconds,
                        round(act.duration_seconds / 60, 1),
                        act.source,
                        act.note,
                    ]
                )
        return len(activities)