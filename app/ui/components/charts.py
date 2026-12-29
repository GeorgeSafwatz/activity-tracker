from __future__ import annotations

from datetime import date

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.models.activity import Activity, CategoryBreakdown
from app.ui import theme
from app.utils.time_helpers import format_duration


class DailyChartsPanel(ctk.CTkFrame):
    """Dashboard panel showing category donut chart and top activities bar chart."""

    def __init__(self, parent: ctk.CTkFrame) -> None:
        super().__init__(
            parent,
            fg_color=theme.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_COLOR,
        )
        self._figure = Figure(figsize=(5.5, 4.2), dpi=96)
        self._canvas = FigureCanvasTkAgg(self._figure, master=self)
        self._canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

    def render(self, breakdowns: list[CategoryBreakdown], activities: list[Activity]) -> None:
        colors = theme.chart_palette()
        self._figure.clear()
        self._figure.patch.set_facecolor(colors["bg"])

        if not breakdowns:
            ax = self._figure.add_subplot(111)
            ax.set_facecolor(colors["bg"])
            ax.text(
                0.5,
                0.5,
                "Log an activity to see your daily charts",
                ha="center",
                va="center",
                fontsize=11,
                color=colors["muted"],
            )
            ax.axis("off")
            self._canvas.draw_idle()
            return

        # Top: Donut chart of time share by category
        ax_pie = self._figure.add_subplot(211)
        ax_pie.set_facecolor(colors["bg"])
        sizes = [b.total_seconds for b in breakdowns]
        wedge_colors = [b.category_color for b in breakdowns]
        labels = [f"{b.category_name} ({b.percentage:.0f}%)" for b in breakdowns]

        ax_pie.pie(
            sizes,
            labels=labels,
            colors=wedge_colors,
            startangle=90,
            wedgeprops={"width": 0.42, "edgecolor": colors["bg"], "linewidth": 2},
            textprops={"color": colors["text"], "fontsize": 8.5},
        )
        ax_pie.set_title("Time by Category", color=colors["text"], fontsize=10.5, pad=6, fontweight="bold")

        # Bottom: Horizontal bar chart of longest activities
        top_acts = sorted(activities, key=lambda a: a.duration_seconds, reverse=True)[:5]
        top_acts.reverse()
        ax_bar = self._figure.add_subplot(212)
        ax_bar.set_facecolor(colors["bg"])
        names = [a.title[:22] + "…" if len(a.title) > 22 else a.title for a in top_acts]
        mins = [a.duration_seconds / 60 for a in top_acts]
        bar_colors = [a.category_color for a in top_acts]

        bars = ax_bar.barh(names, mins, color=bar_colors, height=0.58)
        ax_bar.set_title("Longest Activities Today", color=colors["text"], fontsize=10.5, pad=6, fontweight="bold")
        ax_bar.tick_params(axis="x", colors=colors["muted"], labelsize=8)
        ax_bar.tick_params(axis="y", colors=colors["text"], labelsize=8.5)
        ax_bar.spines["top"].set_visible(False)
        ax_bar.spines["right"].set_visible(False)
        ax_bar.spines["left"].set_color(colors["grid"])
        ax_bar.spines["bottom"].set_color(colors["grid"])

        for bar, act in zip(bars, top_acts):
            ax_bar.text(
                bar.get_width() + max(mins) * 0.02,
                bar.get_y() + bar.get_height() / 2,
                format_duration(act.duration_seconds),
                va="center",
                fontsize=7.5,
                color=colors["muted"],
            )

        self._figure.tight_layout(pad=1.6)
        self._canvas.draw_idle()


class TrendBarChart(ctk.CTkFrame):
    """Bar chart showing daily total hours over a selected date range."""

    def __init__(self, parent: ctk.CTkFrame) -> None:
        super().__init__(
            parent,
            fg_color=theme.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_COLOR,
        )
        self._figure = Figure(figsize=(7.5, 2.7), dpi=96)
        self._canvas = FigureCanvasTkAgg(self._figure, master=self)
        self._canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=8)

    def render(self, daily_totals: list[tuple[date, int]]) -> None:
        colors = theme.chart_palette()
        self._figure.clear()
        self._figure.patch.set_facecolor(colors["bg"])

        ax = self._figure.add_subplot(111)
        ax.set_facecolor(colors["bg"])

        if not daily_totals:
            ax.text(0.5, 0.5, "No data for this range", ha="center", va="center", color=colors["muted"])
            ax.axis("off")
            self._canvas.draw_idle()
            return

        labels = [d.strftime("%b %d") if len(daily_totals) > 10 else d.strftime("%a\n%d") for d, _ in daily_totals]
        hours = [secs / 3600 for _, secs in daily_totals]

        ax.bar(labels, hours, color=colors["bar"], width=0.6)
        ax.set_ylabel("Hours", color=colors["muted"], fontsize=9)
        ax.set_title("Daily Logged Hours", color=colors["text"], fontsize=11, fontweight="bold", pad=8)
        ax.tick_params(axis="x", colors=colors["muted"], labelsize=7.5)
        ax.tick_params(axis="y", colors=colors["muted"], labelsize=8)
        ax.grid(axis="y", color=colors["grid"], linestyle="--", linewidth=0.6, alpha=0.7)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(colors["grid"])
        ax.spines["bottom"].set_color(colors["grid"])

        if len(daily_totals) > 14:
            step = max(len(daily_totals) // 10, 1)
            for idx, label in enumerate(ax.get_xticklabels()):
                if idx % step != 0:
                    label.set_visible(False)

        self._figure.tight_layout(pad=1.2)
        self._canvas.draw_idle()