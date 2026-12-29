from __future__ import annotations

import flet as ft

from app.data.activity_repo import ActivityRepository
from app.data.category_repo import CategoryRepository
from app.data.database import Database
from app.services.activity_service import ActivityService
from app.services.analytics_service import AnalyticsService
from app.services.startup_service import StartupService
from app.services.timer_service import TimerService
from app.ui.app_window import build_app
from app.utils.logger import setup_logger


def main() -> None:
    logger = setup_logger()
    logger.info("Starting DayTracker (Flet UI)...")

    db = Database()
    db.initialize()

    category_repo = CategoryRepository(db)
    activity_repo = ActivityRepository(db)

    activity_service = ActivityService(activity_repo, category_repo)
    analytics_service = AnalyticsService(activity_repo)
    timer_service = TimerService()
    startup_service = StartupService()

    if startup_service.settings.launch_on_startup:
        startup_service.apply_windows_startup(True)

    ft.app(
        target=lambda page: build_app(
            page=page,
            activity_service=activity_service,
            analytics_service=analytics_service,
            timer_service=timer_service,
            startup_service=startup_service,
        )
    )


if __name__ == "__main__":
    main()