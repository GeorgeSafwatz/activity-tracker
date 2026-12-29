from datetime import date, timedelta
from pathlib import Path

import pytest

from app.data.activity_repo import ActivityRepository
from app.data.category_repo import CategoryRepository
from app.data.database import Database
from app.services.activity_service import ActivityService, ValidationError
from app.services.analytics_service import AnalyticsService
from app.services.timer_service import TimerService


def _setup_services(tmp_path: Path) -> tuple[ActivityService, AnalyticsService]:
    db = Database(tmp_path / "test.db")
    db.initialize()
    cat_repo = CategoryRepository(db)
    act_repo = ActivityRepository(db)
    return ActivityService(act_repo, cat_repo), AnalyticsService(act_repo)


def test_daily_summary_and_insight(tmp_path: Path) -> None:
    act_svc, analytics = _setup_services(tmp_path)
    categories = {c.name: c.id for c in act_svc.list_categories()}

    today = date.today()
    yesterday = today - timedelta(days=1)

    act_svc.log_activity("Math Study", categories["Study"], 3600, today)
    act_svc.log_activity("Gym", categories["Workout"], 1800, today)
    act_svc.log_activity("Reading", categories["Study"], 1800, yesterday)

    summary = analytics.get_daily_summary(today)
    assert summary.total_seconds == 5400
    assert summary.previous_day_seconds == 1800
    assert summary.activity_count == 2
    assert summary.top_category is not None
    assert summary.top_category.category_name == "Study"
    assert "Study" in summary.insight
    assert "more" in summary.insight


def test_validation_and_csv_export(tmp_path: Path) -> None:
    act_svc, _ = _setup_services(tmp_path)
    study_id = act_svc.list_categories()[0].id

    with pytest.raises(ValidationError):
        act_svc.log_activity("", study_id, 600)
    with pytest.raises(ValidationError):
        act_svc.log_activity("Bad duration", study_id, 0)

    act_svc.log_activity("Python Practice", study_id, 1200)
    csv_path = tmp_path / "export.csv"
    count = act_svc.export_to_csv(csv_path)
    assert count == 1
    assert "Python Practice" in csv_path.read_text(encoding="utf-8")


def test_timer_persistence_and_clear(tmp_path: Path) -> None:
    state_file = tmp_path / "timer.json"
    timer = TimerService(state_file)
    timer.start("Deep Work", category_id=1, note="Focus")
    assert timer.is_running is True

    # Simulate app restart: new TimerService instance loads persisted state
    reloaded = TimerService(state_file)
    assert reloaded.is_active is True
    assert reloaded.state is not None
    assert reloaded.state.title == "Deep Work"

    reloaded.pause()
    assert reloaded.is_running is False
    reloaded.discard()
    assert not state_file.exists() 