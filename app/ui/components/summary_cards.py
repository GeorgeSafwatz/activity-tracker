from __future__ import annotations

import customtkinter as ctk

from app.models.activity import DailySummary
from app.ui import theme
from app.utils.time_helpers import format_duration


class SummaryCardsRow(ctk.CTkFrame):
    """Row of four KPI cards for today's snapshot."""

    def __init__(self, parent: ctk.CTkFrame) -> None:
        super().__init__(parent, fg_color="transparent")
        for i in range(4):
            self.grid_columnconfigure(i, weight=1, uniform="kpi")

        self._total_val = self._make_card(0, "TOTAL LOGGED TODAY", "0s")
        self._top_val = self._make_card(1, "TOP CATEGORY", "—")
        self._count_val = self._make_card(2, "ACTIVITIES", "0")
        self._delta_val = self._make_card(3, "VS. YESTERDAY", "—")

    def _make_card(self, column: int, label: str, initial: str) -> ctk.CTkLabel:
        card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_COLOR,
        )
        padx = (0, 10) if column < 3 else (0, 0)
        card.grid(row=0, column=column, sticky="ew", padx=padx)

        ctk.CTkLabel(
            card,
            text=label,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=theme.TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(14, 2))

        value_label = ctk.CTkLabel(
            card,
            text=initial,
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        )
        value_label.pack(anchor="w", padx=16, pady=(0, 14))
        return value_label

    def update_summary(self, summary: DailySummary) -> None:
        self._total_val.configure(text=format_duration(summary.total_seconds))
        self._top_val.configure(
            text=summary.top_category.category_name if summary.top_category else "—"
        )
        self._count_val.configure(text=str(summary.activity_count))

        diff = summary.total_seconds - summary.previous_day_seconds
        if summary.previous_day_seconds == 0 and summary.total_seconds == 0:
            self._delta_val.configure(text="—", text_color=theme.TEXT_PRIMARY)
        elif diff > 0:
            self._delta_val.configure(text=f"+{format_duration(diff)}", text_color=theme.SUCCESS)
        elif diff < 0:
            self._delta_val.configure(text=f"-{format_duration(abs(diff))}", text_color=theme.DANGER)
        else:
            self._delta_val.configure(text="Same", text_color=theme.TEXT_PRIMARY)