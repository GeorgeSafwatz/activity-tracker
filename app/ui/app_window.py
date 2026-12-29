from __future__ import annotations

import asyncio
from datetime import date

import flet as ft

from app.config import APP_NAME
from app.services.activity_service import ActivityService
from app.services.analytics_service import AnalyticsService
from app.services.startup_service import StartupService
from app.services.timer_service import TimerService
from app.ui.components.dialogs import open_timer_recovery_dialog
from app.ui.theme import build_dark_theme, build_light_theme, to_theme_mode
from app.ui.views.dashboard_view import DashboardView
from app.ui.views.history_view import HistoryView
from app.ui.views.settings_view import SettingsView
from app.utils.time_helpers import format_clock


def build_app(
    page: ft.Page,
    activity_service: ActivityService,
    analytics_service: AnalyticsService,
    timer_service: TimerService,
    startup_service: StartupService,
) -> None:
    page.title = APP_NAME
    page.window.width = 1180
    page.window.height = 760
    page.window.min_width = 960
    page.window.min_height = 640
    page.window.center()

    page.theme = build_light_theme()
    page.dark_theme = build_dark_theme()
    page.theme_mode = to_theme_mode(startup_service.settings.theme)
    page.padding = 0

    def on_data_changed() -> None:
        dashboard.refresh()
        history.refresh()
        settings.refresh()
        page.update()

    def on_theme_changed(mode: str) -> None:
        page.theme_mode = to_theme_mode(mode)
        page.update()

    dashboard = DashboardView(page, activity_service, analytics_service, timer_service, on_data_changed)
    history = HistoryView(page, activity_service, analytics_service, on_data_changed)
    settings = SettingsView(page, activity_service, startup_service, on_theme_changed, on_data_changed)

    views = [dashboard, history, settings]
    content_area = ft.Container(expand=True, padding=24, content=dashboard)

    mini_timer_title = ft.Text("", size=11, weight=ft.FontWeight.W_600, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
    mini_timer_clock = ft.Text("00:00:00", size=14, weight=ft.FontWeight.BOLD, font_family="Consolas")
    mini_timer_pill = ft.Container(
        visible=False,
        margin=10,
        padding=10,
        border_radius=12,
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        content=ft.Column([mini_timer_title, mini_timer_clock], spacing=2),
    )

    def switch_view(index: int) -> None:
        content_area.content = views[index]
        if index == 0:
            dashboard.refresh()
        elif index == 1:
            history.refresh()
        else:
            settings.refresh()
        page.update()

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=92,
        leading=ft.Container(
            padding=ft.padding.only(top=16, bottom=12),
            content=ft.Icon(ft.Icons.TIMELAPSE_ROUNDED, size=32, color=ft.Colors.PRIMARY),
        ),
        trailing=mini_timer_pill,
        destinations=[
            ft.NavigationRailDestination(
                icon=ft.Icons.DASHBOARD_OUTLINED,
                selected_icon=ft.Icons.DASHBOARD_ROUNDED,
                label="Dashboard",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.BAR_CHART_OUTLINED,
                selected_icon=ft.Icons.BAR_CHART_ROUNDED,
                label="History",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.SETTINGS_OUTLINED,
                selected_icon=ft.Icons.SETTINGS_ROUNDED,
                label="Settings",
            ),
        ],
        on_change=lambda e: switch_view(e.control.selected_index),
    )

    page.add(
        ft.Row(
            [
                rail,
                ft.VerticalDivider(width=1, color=ft.Colors.OUTLINE_VARIANT),
                content_area,
            ],
            expand=True,
            spacing=0,
        )
    )

    # Background live timer updater
    async def timer_loop() -> None:
        while True:
            if timer_service.is_active and timer_service.state is not None:
                dashboard.sync_timer_ui()
                mini_timer_pill.visible = True
                mini_timer_title.value = timer_service.state.title
                mini_timer_clock.value = format_clock(timer_service.elapsed_seconds())
                page.update()
            elif mini_timer_pill.visible:
                mini_timer_pill.visible = False
                dashboard.sync_timer_ui()
                page.update()
            await asyncio.sleep(0.5)

    page.run_task(timer_loop)

    # Crash-safe timer recovery prompt
    if timer_service.is_active and timer_service.state is not None:
        state = timer_service.state
        elapsed = timer_service.elapsed_seconds()

        def save_recovered() -> None:
            stopped = timer_service.stop_and_clear()
            if stopped is not None:
                s, secs = stopped
                activity_service.log_activity(
                    title=s.title,
                    category_id=s.category_id,
                    duration_seconds=max(1, min(secs, 24 * 3600)),
                    activity_date=date.today(),
                    note=s.note,
                    source="timer",
                )
                on_data_changed()

        open_timer_recovery_dialog(
            page,
            title=state.title,
            elapsed_seconds=elapsed,
            on_save=save_recovered,
            on_discard=timer_service.discard,
        )