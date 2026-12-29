from __future__ import annotations

from collections.abc import Callable
from datetime import date
from tkinter import messagebox

import customtkinter as ctk

from app.models.activity import Activity
from app.services.activity_service import ActivityService
from app.services.analytics_service import AnalyticsService
from app.services.timer_service import TimerService
from app.ui import theme
from app.ui.components.activity_form import ActivityFormPanel
from app.ui.components.charts import DailyChartsPanel
from app.ui.components.dialogs import EditActivityDialog
from app.ui.components.summary_cards import SummaryCardsRow
from app.utils.time_helpers import format_duration


class DashboardView(ctk.CTkFrame):
    """Main landing view shown on Windows startup."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        activity_service: ActivityService,
        analytics_service: AnalyticsService,
        timer_service: TimerService,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self._activity_service = activity_service
        self._analytics = analytics_service
        self._timer = timer_service
        self._on_data_changed = on_data_changed

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Header & Insight banner
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(
            header,
            text=f"Today · {date.today().strftime('%A, %B %d')}",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w")

        self._insight_label = ctk.CTkLabel(
            header,
            text="",
            font=ctk.CTkFont(size=13),
            text_color=theme.TEXT_MUTED,
            wraplength=820,
            justify="left",
        )
        self._insight_label.pack(anchor="w", pady=(2, 0))

        # KPI Cards
        self._cards = SummaryCardsRow(self)
        self._cards.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        # Quick Entry & Live Timer
        self._form = ActivityFormPanel(
            self,
            activity_service=activity_service,
            timer_service=timer_service,
            on_activity_saved=self._notify_change,
            on_categories_changed=self._notify_change,
        )
        self._form.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        # Split: Charts (left) + Today's Log (right)
        split = ctk.CTkFrame(self, fg_color="transparent")
        split.grid(row=3, column=0, sticky="nsew")
        split.grid_columnconfigure(0, weight=55)
        split.grid_columnconfigure(1, weight=45)
        split.grid_rowconfigure(0, weight=1)

        self._charts = DailyChartsPanel(split)
        self._charts.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        log_card = ctk.CTkFrame(
            split,
            fg_color=theme.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_COLOR,
        )
        log_card.grid(row=0, column=1, sticky="nsew")
        ctk.CTkLabel(
            log_card,
            text="Today's Activities",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w", padx=14, pady=(12, 6))

        self._log_scroll = ctk.CTkScrollableFrame(log_card, fg_color="transparent")
        self._log_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.refresh()

    def _notify_change(self) -> None:
        self.refresh()
        self._on_data_changed()

    def refresh(self) -> None:
        today = date.today()
        summary = self._analytics.get_daily_summary(today)
        activities = self._activity_service.get_by_date(today)

        self._form.refresh_categories()
        self._insight_label.configure(text=summary.insight)
        self._cards.update_summary(summary)
        self._charts.render(summary.breakdowns, activities)
        self._render_log(activities)

    def _render_log(self, activities: list[Activity]) -> None:
        for child in self._log_scroll.winfo_children():
            child.destroy()

        if not activities:
            ctk.CTkLabel(
                self._log_scroll,
                text="No activities logged yet today.",
                text_color=theme.TEXT_MUTED,
            ).pack(pady=24)
            return

        for act in activities:
            row = ctk.CTkFrame(
                self._log_scroll,
                fg_color=theme.BG_SUBTLE,
                corner_radius=8,
            )
            row.pack(fill="x", pady=4, padx=2)

            dot = ctk.CTkLabel(row, text="●", text_color=act.category_color, font=ctk.CTkFont(size=14))
            dot.pack(side="left", padx=(10, 8), pady=10)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True, pady=6)
            ctk.CTkLabel(
                info,
                text=act.title,
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).pack(fill="x")
            ctk.CTkLabel(
                info,
                text=f"{act.category_name} · {format_duration(act.duration_seconds)}",
                font=ctk.CTkFont(size=11),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            ).pack(fill="x")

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
                hover_color=theme.BORDER_COLOR,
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
                hover_color=theme.BORDER_COLOR,
                command=lambda a=act: self._delete_activity(a),
            ).pack(side="right", padx=(0, 2))

    def _delete_activity(self, activity: Activity) -> None:
        if messagebox.askyesno("Delete Activity", f"Delete \"{activity.title}\"?"):
            self._activity_service.delete_activity(activity.id)
            self._notify_change()