from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from datetime import date

import flet as ft

from app.models.activity import Activity
from app.services.activity_service import ActivityService
from app.services.analytics_service import AnalyticsService
from app.ui.components.dialogs import open_edit_activity_dialog
from app.utils.time_helpers import current_month_range, format_duration, last_n_days_range


class HistoryView(ft.Column):
    """Descriptive history & trends with KPIs, category/activity breakdowns, and day-grouped logs."""

    def __init__(
        self,
        page: ft.Page,
        activity_service: ActivityService,
        analytics_service: AnalyticsService,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(expand=True, scroll=ft.ScrollMode.AUTO, spacing=16)
        self._page_ref = page
        self._service = activity_service
        self._analytics = analytics_service
        self._on_data_changed = on_data_changed

        # Filters
        self._range_seg = ft.SegmentedButton(
            selected={"7"},
            allow_multiple_selection=False,
            segments=[
                ft.Segment(value="7", label=ft.Text("7 Days")),
                ft.Segment(value="30", label=ft.Text("30 Days")),
                ft.Segment(value="month", label=ft.Text("This Month")),
            ],
            on_change=lambda _: self._refresh_and_update(),
        )
        self._cat_filter = ft.Dropdown(
            label="Category",
            width=180,
            dense=True,
            value="all",
            on_change=lambda _: self._refresh_and_update(),
        )
        self._search = ft.TextField(
            label="Search",
            hint_text="Filter by title or note...",
            expand=True,
            dense=True,
            on_submit=lambda _: self._refresh_and_update(),
        )

        # KPI Cards
        self._kpi_total = ft.Text("0s", size=22, weight=ft.FontWeight.BOLD)
        self._kpi_avg = ft.Text("0s", size=22, weight=ft.FontWeight.BOLD)
        self._kpi_count = ft.Text("0", size=22, weight=ft.FontWeight.BOLD)
        self._kpi_top = ft.Text("—", size=22, weight=ft.FontWeight.BOLD)

        kpi_row = ft.Row(
            [
                self._kpi_card("TOTAL TIME", self._kpi_total, ft.Icons.SCHEDULE_ROUNDED),
                self._kpi_card("DAILY AVERAGE", self._kpi_avg, ft.Icons.CALENDAR_VIEW_DAY_ROUNDED),
                self._kpi_card("ACTIVITIES", self._kpi_count, ft.Icons.FORMAT_LIST_BULLETED_ROUNDED),
                self._kpi_card("TOP CATEGORY", self._kpi_top, ft.Icons.STAR_ROUNDED),
            ],
            spacing=12,
        )

        # Bar Chart
        self._bar_chart = ft.BarChart(
            bar_groups=[],
            border=ft.border.all(0, ft.Colors.TRANSPARENT),
            horizontal_grid_lines=ft.ChartGridLines(interval=1, width=0.6, color=ft.Colors.OUTLINE_VARIANT),
            left_axis=ft.ChartAxis(labels_size=36),
            bottom_axis=ft.ChartAxis(labels_size=28),
            tooltip_bgcolor=ft.Colors.INVERSE_SURFACE,
            expand=True,
        )

        # Breakdowns & Grouped Log containers
        self._category_breakdown_list = ft.Column(spacing=10)
        self._activity_breakdown_list = ft.Column(spacing=10)
        self._summary_text = ft.Text("", size=14, weight=ft.FontWeight.W_600)
        self._rows_list = ft.Column(spacing=10)

        self.controls = [
            ft.Text("History & Trends", size=26, weight=ft.FontWeight.BOLD),
            ft.Container(
                padding=14,
                border_radius=16,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Row(
                    [
                        self._range_seg,
                        self._cat_filter,
                        self._search,
                        ft.FilledButton("Apply", on_click=lambda _: self._refresh_and_update()),
                    ],
                    spacing=12,
                ),
            ),
            kpi_row,
            ft.Container(
                height=240,
                padding=20,
                border_radius=16,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    [
                        ft.Text("Daily Logged Hours", size=15, weight=ft.FontWeight.W_600),
                        ft.Container(expand=True, content=self._bar_chart),
                    ],
                    spacing=8,
                ),
            ),
            ft.Row(
                [
                    ft.Container(
                        expand=True,
                        padding=20,
                        border_radius=16,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                        border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                        content=ft.Column(
                            [
                                ft.Text("Breakdown by Category", size=15, weight=ft.FontWeight.W_600),
                                self._category_breakdown_list,
                            ],
                            spacing=12,
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        padding=20,
                        border_radius=16,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                        border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                        content=ft.Column(
                            [
                                ft.Text("Breakdown by Activity", size=15, weight=ft.FontWeight.W_600),
                                self._activity_breakdown_list,
                            ],
                            spacing=12,
                        ),
                    ),
                ],
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            ft.Container(
                padding=20,
                border_radius=16,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column([self._summary_text, self._rows_list], spacing=12),
            ),
        ]
        self.refresh()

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

    def _refresh_and_update(self) -> None:
        self.refresh()
        self._page_ref.update()

    def _selected_range(self) -> tuple[date, date]:
        choice = next(iter(self._range_seg.selected), "7")
        if choice == "30":
            return last_n_days_range(30)
        if choice == "month":
            return current_month_range()
        return last_n_days_range(7)

    def refresh(self) -> None:
        categories = self._service.list_categories()
        options = [ft.dropdown.Option(key="all", text="All Categories")] + [
            ft.dropdown.Option(key=str(c.id), text=c.name) for c in categories
        ]
        valid_keys = {o.key for o in options}
        self._cat_filter.options = options
        if self._cat_filter.value not in valid_keys:
            self._cat_filter.value = "all"

        cat_id = None if self._cat_filter.value == "all" else int(self._cat_filter.value)
        start, end = self._selected_range()
        search = (self._search.value or "").strip()

        daily_totals = self._analytics.get_daily_totals(start, end, category_id=cat_id)
        activities = self._service.get_in_range(start, end, category_id=cat_id, search=search)
        total_secs = sum(a.duration_seconds for a in activities)
        num_days = max((end - start).days + 1, 1)

        # Category breakdowns computed from the filtered activities (respects search too)
        cat_groups: dict[int, tuple[str, str, int, int]] = {}
        for act in activities:
            if act.category_id in cat_groups:
                name, color, secs, cnt = cat_groups[act.category_id]
                cat_groups[act.category_id] = (name, color, secs + act.duration_seconds, cnt + 1)
            else:
                cat_groups[act.category_id] = (act.category_name, act.category_color, act.duration_seconds, 1)
        sorted_cats = sorted(cat_groups.values(), key=lambda item: item[2], reverse=True)

        # Update KPI cards
        self._kpi_total.value = format_duration(total_secs)
        self._kpi_avg.value = format_duration(int(total_secs / num_days))
        self._kpi_count.value = str(len(activities))
        self._kpi_top.value = sorted_cats[0][0] if sorted_cats else "—"

        # Update Bar Chart
        max_hrs = max((secs / 3600 for _, secs in daily_totals), default=1.0)
        self._bar_chart.max_y = max(round(max_hrs + 0.5, 1), 1.0)
        self._bar_chart.bar_groups = [
            ft.BarChartGroup(
                x=i,
                bar_rods=[
                    ft.BarChartRod(
                        from_y=0,
                        to_y=round(secs / 3600, 2),
                        width=18 if len(daily_totals) <= 10 else 8,
                        color=ft.Colors.PRIMARY,
                        border_radius=4,
                        tooltip=f"{d.strftime('%b %d')}: {format_duration(secs)}",
                    )
                ],
            )
            for i, (d, secs) in enumerate(daily_totals)
        ]

        step = 1 if len(daily_totals) <= 10 else max(len(daily_totals) // 8, 1)
        self._bar_chart.bottom_axis.labels = [
            ft.ChartAxisLabel(
                value=i,
                label=ft.Text(d.strftime("%a %d") if len(daily_totals) <= 10 else d.strftime("%m/%d"), size=10),
            )
            for i, (d, _) in enumerate(daily_totals)
            if i % step == 0
        ]

        # Category Breakdown Panel
        if sorted_cats and total_secs > 0:
            self._category_breakdown_list.controls = [
                self._breakdown_row(
                    label=name,
                    meta=f"{cnt} session{'s' if cnt != 1 else ''}",
                    duration=format_duration(secs),
                    ratio=secs / total_secs,
                    color=color,
                )
                for name, color, secs, cnt in sorted_cats
            ]
        else:
            self._category_breakdown_list.controls = [
                ft.Text("No category data for this range.", size=13, color=ft.Colors.ON_SURFACE_VARIANT)
            ]

        # Individual Activity Breakdown Panel (grouped by title, case-insensitive)
        act_groups: dict[str, tuple[str, str, int, int]] = {}
        for act in activities:
            key = act.title.strip().lower()
            if key in act_groups:
                display, color, secs, cnt = act_groups[key]
                act_groups[key] = (display, color, secs + act.duration_seconds, cnt + 1)
            else:
                act_groups[key] = (act.title, act.category_color, act.duration_seconds, 1)
        sorted_acts = sorted(act_groups.values(), key=lambda item: item[2], reverse=True)[:8]

        if sorted_acts and total_secs > 0:
            self._activity_breakdown_list.controls = [
                self._breakdown_row(
                    label=display,
                    meta=f"{cnt}×",
                    duration=format_duration(secs),
                    ratio=secs / total_secs,
                    color=color,
                )
                for display, color, secs, cnt in sorted_acts
            ]
        else:
            self._activity_breakdown_list.controls = [
                ft.Text("No activities logged for this range.", size=13, color=ft.Colors.ON_SURFACE_VARIANT)
            ]

        # Day-by-Day Activity Log
        self._summary_text.value = (
            f"Daily Log · {len(activities)} activities · Total {format_duration(total_secs)} ({start} to {end})"
        )
        self._rows_list.controls = self._build_grouped_day_controls(activities)

    @staticmethod
    def _breakdown_row(label: str, meta: str, duration: str, ratio: float, color: str) -> ft.Column:
        pct = round(ratio * 100, 1)
        return ft.Column(
            [
                ft.Row(
                    [
                        ft.Container(width=10, height=10, border_radius=5, bgcolor=color),
                        ft.Text(label, size=13, weight=ft.FontWeight.W_600, expand=True),
                        ft.Text(meta, size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(
                            f"{duration} ({pct:.0f}%)",
                            size=12,
                            weight=ft.FontWeight.W_600,
                        ),
                    ],
                    spacing=8,
                ),
                ft.ProgressBar(value=max(0.0, min(1.0, ratio)), color=color, bgcolor=ft.Colors.SURFACE),
            ],
            spacing=4,
        )

    def _build_grouped_day_controls(self, activities: list[Activity]) -> list[ft.Control]:
        if not activities:
            return [ft.Text("No activities match these filters.", size=13, color=ft.Colors.ON_SURFACE_VARIANT)]

        by_day: dict[date, list[Activity]] = defaultdict(list)
        for act in activities:
            by_day[act.activity_date].append(act)

        controls: list[ft.Control] = []
        for day in sorted(by_day.keys(), reverse=True):
            day_acts = by_day[day]
            day_total = sum(a.duration_seconds for a in day_acts)
            day_label = "Today" if day == date.today() else day.strftime("%A, %b %d, %Y")

            controls.append(
                ft.Container(
                    padding=ft.padding.only(top=6, bottom=2, left=4, right=4),
                    content=ft.Row(
                        [
                            ft.Text(day_label, size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
                            ft.Text(
                                f"{len(day_acts)} entr{'ies' if len(day_acts) != 1 else 'y'} · {format_duration(day_total)}",
                                size=12,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )

            for act in day_acts:
                subtitle = f"{act.category_name} · {format_duration(act.duration_seconds)}"
                if act.note:
                    subtitle += f" · {act.note}"

                controls.append(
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
                                        ft.Text(subtitle, size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                                    ],
                                    spacing=1,
                                    expand=True,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.EDIT_OUTLINED,
                                    icon_size=18,
                                    on_click=lambda _, a=act: open_edit_activity_dialog(
                                        self._page_ref, a, self._service, on_saved=self._on_data_changed
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                                    icon_size=18,
                                    icon_color=ft.Colors.ERROR,
                                    on_click=lambda _, a=act: self._delete(a),
                                ),
                            ],
                            spacing=8,
                        ),
                    )
                )
        return controls

    def _delete(self, act: Activity) -> None:
        self._service.delete_activity(act.id)
        self._on_data_changed()