from __future__ import annotations

from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk

from app.models.activity import Activity
from app.services.activity_service import ActivityService
from app.services.analytics_service import AnalyticsService
from app.ui import theme
from app.ui.components.charts import TrendBarChart
from app.ui.components.dialogs import EditActivityDialog
from app.utils.time_helpers import current_month_range, format_duration, last_n_days_range


class HistoryView(ctk.CTkFrame):
    """Displays weekly/monthly trends, filters, search, and full activity logs."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        activity_service: ActivityService,
        analytics_service: AnalyticsService,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self._activity_service = activity_service
        self._analytics = analytics_service
        self._on_data_changed = on_data_changed
        self._cat_map: dict[str, int | None] = {"All Categories": None}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(
            self,
            text="History & Trends",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))

        # Filter bar
        filters = ctk.CTkFrame(
            self,
            fg_color=theme.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_COLOR,
        )
        filters.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        self._range_seg = ctk.CTkSegmentedButton(
            filters,
            values=["Last 7 Days", "Last 30 Days", "This Month"],
            command=lambda _: self.refresh(),
        )
        self._range_seg.set("Last 7 Days")
        self._range_seg.pack(side="left", padx=12, pady=10)

        self._cat_filter = ctk.CTkOptionMenu(
            filters,
            values=["All Categories"],
            command=lambda _: self.refresh(),
            width=160,
        )
        self._cat_filter.pack(side="left", padx=(0, 10), pady=10)

        self._search_entry = ctk.CTkEntry(filters, placeholder_text="Search activities...")
        self._search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8), pady=10)
        self._search_entry.bind("<Return>", lambda _: self.refresh())

        ctk.CTkButton(
            filters,
            text="Filter",
            width=72,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            command=self.refresh,
        ).pack(side="right", padx=(0, 12), pady=10)

        # Trend Chart
        self._chart = TrendBarChart(self)
        self._chart.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        # Scrollable activity table
        table_card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_COLOR,
        )
        table_card.grid(row=3, column=0, sticky="nsew")
        self._summary_label = ctk.CTkLabel(
            table_card,
            text="",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        )
        self._summary_label.pack(anchor="w", padx=14, pady=(12, 4))

        self._rows_scroll = ctk.CTkScrollableFrame(table_card, fg_color="transparent")
        self._rows_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.refresh()

    def _selected_range(self):
        choice = self._range_seg.get()
        if choice == "Last 30 Days":
            return last_n_days_range(30)
        if choice == "This Month":
            return current_month_range()
        return last_n_days_range(7)

    def refresh(self) -> None:
        categories = self._activity_service.list_categories()
        self._cat_map = {"All Categories": None}
        for c in categories:
            self._cat_map[c.name] = c.id
        current_cat = self._cat_filter.get()
        names = list(self._cat_map.keys())
        self._cat_filter.configure(values=names)
        if current_cat not in names:
            current_cat = "All Categories"
        self._cat_filter.set(current_cat)

        start, end = self._selected_range()
        selected_cat_id = self._cat_map.get(current_cat)
        search = self._search_entry.get().strip()

        daily_totals = self._analytics.get_daily_totals(start, end, category_id=selected_cat_id)
        activities = self._activity_service.get_in_range(
            start, end, category_id=selected_cat_id, search=search
        )

        self._chart.render(daily_totals)
        total_secs = sum(a.duration_seconds for a in activities)
        self._summary_label.configure(
            text=f"{len(activities)} activities · Total {format_duration(total_secs)} ({start} to {end})"
        )
        self._render_rows(activities)

    def _render_rows(self, activities: list[Activity]) -> None:
        for child in self._rows_scroll.winfo_children():
            child.destroy()

        if not activities:
            ctk.CTkLabel(
                self._rows_scroll,
                text="No activities match the selected filters.",
                text_color=theme.TEXT_MUTED,
            ).pack(pady=24)
            return

        for act in activities:
            row = ctk.CTkFrame(self._rows_scroll, fg_color=theme.BG_SUBTLE, corner_radius=8)
            row.pack(fill="x", pady=3, padx=2)

            ctk.CTkLabel(
                row,
                text=act.activity_date.isoformat(),
                width=92,
                font=ctk.CTkFont(size=12),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            ).pack(side="left", padx=(10, 8), pady=8)

            ctk.CTkLabel(row, text="●", text_color=act.category_color, font=ctk.CTkFont(size=13)).pack(
                side="left", padx=(0, 6)
            )
            ctk.CTkLabel(
                row,
                text=act.title,
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                row,
                text=f"{act.category_name} · {format_duration(act.duration_seconds)}",
                font=ctk.CTkFont(size=12),
                text_color=theme.TEXT_MUTED,
            ).pack(side="left", padx=12)

            ctk.CTkButton(
                row,
                text="Edit",
                width=46,
                height=26,
                font=ctk.CTkFont(size=11),
                fg_color="transparent",
                border_width=1,
                border_color=theme.BORDER_COLOR,
                text_color=theme.TEXT_PRIMARY,
                command=lambda a=act: EditActivityDialog(
                    self, a, self._activity_service, on_saved=self._notify_change
                ),
            ).pack(side="right", padx=(4, 8))

            ctk.CTkButton(
                row,
                text="Del",
                width=42,
                height=26,
                font=ctk.CTkFont(size=11),
                fg_color="transparent",
                border_width=1,
                border_color=theme.DANGER,
                text_color=theme.DANGER,
                command=lambda a=act: self._delete(a),
            ).pack(side="right")

    def _delete(self, activity: Activity) -> None:
        if messagebox.askyesno("Delete Activity", f"Delete \"{activity.title}\"?"):
            self._activity_service.delete_activity(activity.id)
            self._notify_change()

    def _notify_change(self) -> None:
        self.refresh()
        self._on_data_changed()