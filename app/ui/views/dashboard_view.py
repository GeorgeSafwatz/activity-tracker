from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta

import flet as ft

from app.models.activity import Activity
from app.services.activity_service import ActivityService, ValidationError
from app.services.analytics_service import AnalyticsService
from app.services.timer_service import TimerService
from app.ui.components.dialogs import open_add_category_dialog, open_edit_activity_dialog
from app.utils.time_helpers import format_clock, format_duration


_TIME_OPTIONS = [
    f"{h:02d}:{m:02d}"
    for h in range(24)
    for m in (0, 15, 30, 45)
]
class DashboardView(ft.Column):
    """Modern Dashboard with KPI cards, Start/End & Live Timer entry, interactive chart, and log."""

    def __init__(
        self,
        page: ft.Page,
        activity_service: ActivityService,
        analytics_service: AnalyticsService,
        timer_service: TimerService,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(expand=True, scroll=ft.ScrollMode.AUTO, spacing=16)
        self._page_ref = page
        self._service = activity_service
        self._analytics = analytics_service
        self._timer = timer_service
        self._on_data_changed = on_data_changed
        self._manual_mode = "range"  # "range" | "duration"
        self._entry_mode = "manual"  # "manual" | "timer"

        # Header
        self._insight_text = ft.Text("", size=13, color=ft.Colors.ON_SURFACE_VARIANT)
        self._header = ft.Column(
            [
                ft.Text(
                    f"Today · {date.today().strftime('%A, %B %d')}",
                    size=26,
                    weight=ft.FontWeight.BOLD,
                ),
                self._insight_text,
            ],
            spacing=4,
        )

        # KPI Cards
        self._kpi_total = self._make_kpi_value("0s")
        self._kpi_top = self._make_kpi_value("—")
        self._kpi_count = self._make_kpi_value("0")
        self._kpi_delta = self._make_kpi_value("—")

        self._kpi_row = ft.Row(
            [
                self._kpi_card("TOTAL LOGGED", self._kpi_total, ft.Icons.SCHEDULE_ROUNDED),
                self._kpi_card("TOP CATEGORY", self._kpi_top, ft.Icons.STAR_ROUNDED),
                self._kpi_card("ACTIVITIES", self._kpi_count, ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED),
                self._kpi_card("VS. YESTERDAY", self._kpi_delta, ft.Icons.TRENDING_UP_ROUNDED),
            ],
            spacing=12,
        )

        # Entry Form Controls
        self._build_entry_controls()

        # Charts + Log Split
        self._pie_chart = ft.PieChart(
            sections=[],
            sections_space=3,
            center_space_radius=46,
            expand=True,
        )
        self._chart_legend = ft.Column(spacing=6)
        self._log_list = ft.Column(spacing=8)

        self._split = ft.Row(
            [
                ft.Container(
                    expand=5,
                    padding=20,
                    border_radius=16,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                    content=ft.Column(
                        [
                            ft.Text("Time by Category", size=15, weight=ft.FontWeight.W_600),
                            ft.Container(height=210, content=self._pie_chart),
                            self._chart_legend,
                        ],
                        spacing=12,
                    ),
                ),
                ft.Container(
                    expand=6,
                    padding=20,
                    border_radius=16,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                    content=ft.Column(
                        [
                            ft.Text("Today's Activities", size=15, weight=ft.FontWeight.W_600),
                            self._log_list,
                        ],
                        spacing=12,
                    ),
                ),
            ],
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

        self.controls = [self._header, self._kpi_row, self._entry_card, self._split]
        self.refresh()

    @staticmethod
    def _make_kpi_value(text: str) -> ft.Text:
        return ft.Text(text, size=22, weight=ft.FontWeight.BOLD)

    @staticmethod
    def _kpi_card(label: str, value_ctrl: ft.Text, icon: str) -> ft.Container:
        return ft.Container(
            expand=True,
            padding=16,
            border_radius=16,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(label, size=11, weight=ft.FontWeight.W_600, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Icon(icon, size=18, color=ft.Colors.PRIMARY),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    value_ctrl,
                ],
                spacing=6,
            ),
        )

    def _build_entry_controls(self) -> None:
        self._entry_error = ft.Text("", color=ft.Colors.ERROR, size=12)

        self._mode_seg = ft.SegmentedButton(
            selected={"manual"},
            allow_multiple_selection=False,
            segments=[
                ft.Segment(value="manual", label=ft.Text("Manual Entry"), icon=ft.Icon(ft.Icons.EDIT_CALENDAR_ROUNDED)),
                ft.Segment(value="timer", label=ft.Text("Live Timer"), icon=ft.Icon(ft.Icons.TIMER_ROUNDED)),
            ],
            on_change=self._on_entry_mode_change,
        )

        # Manual controls
        self._m_title = ft.TextField(label="Activity", hint_text="e.g., Study calculus", expand=3, dense=True)
        self._m_cat = ft.Dropdown(label="Category", expand=2, dense=True)
        self._manual_submode = ft.SegmentedButton(
            selected={"range"},
            allow_multiple_selection=False,
            segments=[
                ft.Segment(value="range", label=ft.Text("Start / End")),
                ft.Segment(value="duration", label=ft.Text("Duration")),
            ],
            on_change=self._on_manual_submode_change,
        )
        time_dd_options = [ft.dropdown.Option(t) for t in _TIME_OPTIONS]
        self._m_start = ft.Dropdown(
            label="Start",
            value="09:00",
            options=time_dd_options,
            width=115,
            dense=True,
            menu_height=260,
        )
        self._m_end = ft.Dropdown(
            label="End",
            value="10:00",
            options=time_dd_options,
            width=115,
            dense=True,
            menu_height=260,
        )
        self._range_row = ft.Row([self._m_start, ft.Text("to"), self._m_end], spacing=8)
        self._range_row = ft.Row([self._m_start, ft.Text("to"), self._m_end], spacing=8)

        self._m_hours = ft.TextField(label="Hours", hint_text="0", width=85, dense=True)
        self._m_mins = ft.TextField(label="Mins", hint_text="30", width=85, dense=True)
        self._duration_row = ft.Row([self._m_hours, self._m_mins], spacing=8, visible=False)

        self._m_note = ft.TextField(label="Note (optional)", expand=True, dense=True)

        self._manual_panel = ft.Column(
            [
                ft.Row(
                    [
                        self._m_title,
                        self._m_cat,
                        ft.IconButton(
                            icon=ft.Icons.ADD_CIRCLE_OUTLINE_ROUNDED,
                            tooltip="Add new category",
                            on_click=lambda _: open_add_category_dialog(
                                self._page_ref, self._service, on_created=self._on_data_changed
                            ),
                        ),
                    ],
                    spacing=10,
                ),
                ft.Row(
                    [
                        self._manual_submode,
                        self._range_row,
                        self._duration_row,
                        self._m_note,
                        ft.FilledButton("Log Activity", icon=ft.Icons.CHECK_ROUNDED, on_click=self._log_manual),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=12,
        )

        # Live Timer controls
        self._t_title = ft.TextField(label="Activity", hint_text="What are you working on?", expand=3, dense=True)
        self._t_cat = ft.Dropdown(label="Category", expand=2, dense=True)
        self._clock_text = ft.Text("00:00:00", size=28, weight=ft.FontWeight.BOLD, font_family="Consolas")
        self._btn_start = ft.FilledButton("Start", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=self._start_or_resume)
        self._btn_pause = ft.OutlinedButton("Pause", icon=ft.Icons.PAUSE_ROUNDED, on_click=self._pause_timer)
        self._btn_stop = ft.FilledButton(
            "Stop & Save",
            icon=ft.Icons.STOP_ROUNDED,
            style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
            on_click=self._stop_and_save,
        )

        self._timer_panel = ft.Column(
            [
                ft.Row([self._t_title, self._t_cat], spacing=10),
                ft.Row(
                    [
                        self._clock_text,
                        ft.Row([self._btn_start, self._btn_pause, self._btn_stop], spacing=8),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            spacing=12,
            visible=False,
        )

        self._entry_card = ft.Container(
            padding=20,
            border_radius=16,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text("Quick Log", size=15, weight=ft.FontWeight.W_600),
                            self._mode_seg,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    self._manual_panel,
                    self._timer_panel,
                    self._entry_error,
                ],
                spacing=12,
            ),
        )

    def _on_entry_mode_change(self, e: ft.ControlEvent) -> None:
        self._entry_mode = next(iter(self._mode_seg.selected), "manual")
        self._manual_panel.visible = self._entry_mode == "manual"
        self._timer_panel.visible = self._entry_mode == "timer"
        self._entry_error.value = ""
        self._page_ref.update()

    def _on_manual_submode_change(self, e: ft.ControlEvent) -> None:
        self._manual_mode = next(iter(self._manual_submode.selected), "range")
        self._range_row.visible = self._manual_mode == "range"
        self._duration_row.visible = self._manual_mode == "duration"
        self._entry_error.value = ""
        self._page_ref.update()

    def _log_manual(self, _: ft.ControlEvent) -> None:
        self._entry_error.value = ""
        note = (self._m_note.value or "").strip()

        if self._manual_mode == "range":
            s_raw = (self._m_start.value or "").strip()
            e_raw = (self._m_end.value or "").strip()
            try:
                s_dt = datetime.strptime(s_raw, "%H:%M")
                e_dt = datetime.strptime(e_raw, "%H:%M")
            except ValueError:
                self._entry_error.value = "Use 24-hour HH:MM format (e.g., 09:30 and 11:15)."
                self._page_ref.update()
                return
            if e_dt <= s_dt:
                e_dt += timedelta(days=1)
            total_seconds = int((e_dt - s_dt).total_seconds())
            tag = f"{s_raw}-{e_raw}"
            note = f"{tag} | {note}" if note else tag
        else:
            try:
                h = int((self._m_hours.value or "0").strip() or 0)
                m = int((self._m_mins.value or "0").strip() or 0)
                total_seconds = h * 3600 + m * 60
            except ValueError:
                self._entry_error.value = "Hours and minutes must be whole numbers."
                self._page_ref.update()
                return

        if not self._m_cat.value:
            self._entry_error.value = "Select a category."
            self._page_ref.update()
            return

        try:
            self._service.log_activity(
                title=self._m_title.value or "",
                category_id=int(self._m_cat.value),
                duration_seconds=total_seconds,
                activity_date=date.today(),
                note=note,
                source="manual",
            )
        except ValidationError as exc:
            self._entry_error.value = str(exc)
            self._page_ref.update()
            return

        self._m_title.value = ""
        self._m_start.value = self._m_end.value or "09:00"
        self._m_hours.value = ""
        self._m_mins.value = ""
        self._m_note.value = ""
        self._on_data_changed()

    def _start_or_resume(self, _: ft.ControlEvent) -> None:
        if self._timer.is_active and self._timer.state and self._timer.state.is_paused:
            self._timer.resume()
        else:
            if not self._t_cat.value:
                self._entry_error.value = "Select a category before starting the timer."
                self._page_ref.update()
                return
            self._timer.start(self._t_title.value or "", category_id=int(self._t_cat.value))
        self.sync_timer_ui()

    def _pause_timer(self, _: ft.ControlEvent) -> None:
        self._timer.pause()
        self.sync_timer_ui()

    def _stop_and_save(self, _: ft.ControlEvent) -> None:
        stopped = self._timer.stop_and_clear()
        if stopped is None:
            return
        state, elapsed = stopped
        if elapsed >= 1:
            try:
                self._service.log_activity(
                    title=state.title,
                    category_id=state.category_id,
                    duration_seconds=min(elapsed, 24 * 3600),
                    activity_date=date.today(),
                    note=state.note,
                    source="timer",
                )
            except ValidationError as exc:
                self._entry_error.value = str(exc)
        self._t_title.value = ""
        self.sync_timer_ui()
        self._on_data_changed()

    def sync_timer_ui(self) -> None:
        if not self._timer.is_active:
            self._clock_text.value = "00:00:00"
            self._btn_start.text = "Start"
            self._btn_start.disabled = False
            self._btn_pause.disabled = True
            self._btn_stop.disabled = True
        elif self._timer.state and self._timer.state.is_paused:
            self._clock_text.value = format_clock(self._timer.elapsed_seconds())
            self._btn_start.text = "Resume"
            self._btn_start.disabled = False
            self._btn_pause.disabled = True
            self._btn_stop.disabled = False
        else:
            self._clock_text.value = format_clock(self._timer.elapsed_seconds())
            self._btn_start.text = "Running..."
            self._btn_start.disabled = True
            self._btn_pause.disabled = False
            self._btn_stop.disabled = False

    def _delete_activity(self, activity: Activity) -> None:
        self._service.delete_activity(activity.id)
        self._on_data_changed()

    def refresh(self) -> None:
        categories = self._service.list_categories()
        options = [ft.dropdown.Option(key=str(c.id), text=c.name) for c in categories]
        valid_ids = {str(c.id) for c in categories}

        for dd in (self._m_cat, self._t_cat):
            dd.options = options
            if dd.value not in valid_ids and options:
                dd.value = options[0].key

        today = date.today()
        summary = self._analytics.get_daily_summary(today)
        activities = self._service.get_by_date(today)

        self._insight_text.value = summary.insight
        self._kpi_total.value = format_duration(summary.total_seconds)
        self._kpi_top.value = summary.top_category.category_name if summary.top_category else "—"
        self._kpi_count.value = str(summary.activity_count)

        diff = summary.total_seconds - summary.previous_day_seconds
        if summary.previous_day_seconds == 0 and summary.total_seconds == 0:
            self._kpi_delta.value = "—"
            self._kpi_delta.color = None
        elif diff > 0:
            self._kpi_delta.value = f"+{format_duration(diff)}"
            self._kpi_delta.color = "#10B981"
        elif diff < 0:
            self._kpi_delta.value = f"-{format_duration(abs(diff))}"
            self._kpi_delta.color = "#EF4444"
        else:
            self._kpi_delta.value = "Same"
            self._kpi_delta.color = None

        # Donut Chart
        self._pie_chart.sections = [
            ft.PieChartSection(
                value=b.total_seconds,
                color=b.category_color,
                title=f"{b.percentage:.0f}%" if b.percentage >= 8 else "",
                radius=44,
                title_style=ft.TextStyle(size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
            )
            for b in summary.breakdowns
        ]

        self._chart_legend.controls = (
            [
                ft.Row(
                    [
                        ft.Container(width=10, height=10, border_radius=5, bgcolor=b.category_color),
                        ft.Text(b.category_name, size=13, expand=True),
                        ft.Text(
                            f"{format_duration(b.total_seconds)} ({b.percentage:.0f}%)",
                            size=12,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    spacing=8,
                )
                for b in summary.breakdowns
            ]
            if summary.breakdowns
            else [ft.Text("Log an activity to see your breakdown.", size=13, color=ft.Colors.ON_SURFACE_VARIANT)]
        )

        # Today's log list
        self._log_list.controls = (
            [
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=12, vertical=8),
                    border_radius=12,
                    bgcolor=ft.Colors.SURFACE,
                    border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                    content=ft.Row(
                        [
                            ft.Container(width=10, height=10, border_radius=5, bgcolor=act.category_color),
                            ft.Column(
                                [
                                    ft.Text(act.title, size=13, weight=ft.FontWeight.W_600),
                                    ft.Text(
                                        f"{act.category_name} · {format_duration(act.duration_seconds)}"
                                        + (f" · {act.note}" if act.note else ""),
                                        size=11,
                                        color=ft.Colors.ON_SURFACE_VARIANT,
                                    ),
                                ],
                                spacing=1,
                                expand=True,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.EDIT_OUTLINED,
                                icon_size=18,
                                tooltip="Edit",
                                on_click=lambda _, a=act: open_edit_activity_dialog(
                                    self._page_ref, a, self._service, on_saved=self._on_data_changed
                                ),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                                icon_size=18,
                                icon_color=ft.Colors.ERROR,
                                tooltip="Delete",
                                on_click=lambda _, a=act: self._delete_activity(a),
                            ),
                        ],
                        spacing=8,
                    ),
                )
                for act in activities
            ]
            if activities
            else [ft.Text("No activities logged yet today.", size=13, color=ft.Colors.ON_SURFACE_VARIANT)]
        )

        self.sync_timer_ui()