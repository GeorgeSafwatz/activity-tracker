from __future__ import annotations

from collections.abc import Callable
from datetime import date
from tkinter import messagebox

import customtkinter as ctk

from app.models.category import Category
from app.services.activity_service import ActivityService, ValidationError
from app.services.timer_service import TimerService
from app.ui import theme
from app.ui.components.dialogs import AddCategoryDialog
from app.utils.time_helpers import format_clock


class ActivityFormPanel(ctk.CTkFrame):
    """Tabbed panel for manual activity logging and the live Start/Stop timer."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        activity_service: ActivityService,
        timer_service: TimerService,
        on_activity_saved: Callable[[], None],
        on_categories_changed: Callable[[], None],
    ) -> None:
        super().__init__(
            parent,
            fg_color=theme.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_COLOR,
        )
        self._service = activity_service
        self._timer = timer_service
        self._on_saved = on_activity_saved
        self._on_categories_changed = on_categories_changed
        self._categories: list[Category] = []
        self._cat_map: dict[str, int] = {}

        self._tabs = ctk.CTkTabview(self, fg_color="transparent")
        self._tabs.pack(fill="both", expand=True, padx=14, pady=(6, 12))
        self._manual_tab = self._tabs.add("Manual Entry")
        self._timer_tab = self._tabs.add("Live Timer")

        self._build_manual_tab()
        self._build_timer_tab()
        self.refresh_categories()
        self._sync_timer_controls()
        self._tick()

    def _build_manual_tab(self) -> None:
        row1 = ctk.CTkFrame(self._manual_tab, fg_color="transparent")
        row1.pack(fill="x", pady=(6, 8))
        row1.grid_columnconfigure(0, weight=3)
        row1.grid_columnconfigure(1, weight=2)

        self._m_title = ctk.CTkEntry(row1, placeholder_text="What did you do? (e.g., Math homework)")
        self._m_title.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        cat_wrap = ctk.CTkFrame(row1, fg_color="transparent")
        cat_wrap.grid(row=0, column=1, sticky="ew")
        self._m_cat = ctk.CTkOptionMenu(cat_wrap, values=["Other"])
        self._m_cat.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(
            cat_wrap,
            text="+",
            width=32,
            fg_color=theme.BG_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            hover_color=theme.BORDER_COLOR,
            command=self._open_add_category,
        ).pack(side="right")

        row2 = ctk.CTkFrame(self._manual_tab, fg_color="transparent")
        row2.pack(fill="x")

        self._m_hours = ctk.CTkEntry(row2, width=64, placeholder_text="0")
        self._m_hours.pack(side="left")
        ctk.CTkLabel(row2, text="hr", text_color=theme.TEXT_MUTED).pack(side="left", padx=(4, 10))

        self._m_mins = ctk.CTkEntry(row2, width=64, placeholder_text="30")
        self._m_mins.pack(side="left")
        ctk.CTkLabel(row2, text="min", text_color=theme.TEXT_MUTED).pack(side="left", padx=(4, 12))

        self._m_note = ctk.CTkEntry(row2, placeholder_text="Optional note...")
        self._m_note.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkButton(
            row2,
            text="Log Activity",
            width=120,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            command=self._log_manual,
        ).pack(side="right")

    def _build_timer_tab(self) -> None:
        row1 = ctk.CTkFrame(self._timer_tab, fg_color="transparent")
        row1.pack(fill="x", pady=(6, 10))
        row1.grid_columnconfigure(0, weight=3)
        row1.grid_columnconfigure(1, weight=2)

        self._t_title = ctk.CTkEntry(row1, placeholder_text="Activity name for live timer...")
        self._t_title.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self._t_cat = ctk.CTkOptionMenu(row1, values=["Other"])
        self._t_cat.grid(row=0, column=1, sticky="ew")

        row2 = ctk.CTkFrame(self._timer_tab, fg_color="transparent")
        row2.pack(fill="x")

        self._clock_label = ctk.CTkLabel(
            row2,
            text="00:00:00",
            font=ctk.CTkFont(family="Consolas", size=24, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        )
        self._clock_label.pack(side="left", padx=(4, 16))

        self._btn_start = ctk.CTkButton(
            row2,
            text="Start",
            width=96,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            command=self._start_or_resume,
        )
        self._btn_start.pack(side="left", padx=(0, 8))

        self._btn_pause = ctk.CTkButton(
            row2,
            text="Pause",
            width=90,
            fg_color=theme.BG_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            hover_color=theme.BORDER_COLOR,
            command=self._pause_timer,
        )
        self._btn_pause.pack(side="left", padx=(0, 8))

        self._btn_stop = ctk.CTkButton(
            row2,
            text="Stop & Save",
            width=116,
            fg_color=theme.DANGER,
            hover_color=theme.DANGER_HOVER,
            command=self._stop_and_save,
        )
        self._btn_stop.pack(side="right")

    def refresh_categories(self, select_name: str | None = None) -> None:
        self._categories = self._service.list_categories()
        self._cat_map = {c.name: c.id for c in self._categories}
        names = list(self._cat_map.keys()) or ["Other"]

        current_m = select_name or self._m_cat.get()
        current_t = select_name or self._t_cat.get()

        self._m_cat.configure(values=names)
        self._t_cat.configure(values=names)
        self._m_cat.set(current_m if current_m in names else names[0])
        self._t_cat.set(current_t if current_t in names else names[0])

    def _open_add_category(self) -> None:
        def on_created(cat: Category) -> None:
            self.refresh_categories(select_name=cat.name)
            self._on_categories_changed()

        AddCategoryDialog(self, self._service, on_created=on_created)

    def _log_manual(self) -> None:
        try:
            hours = int(self._m_hours.get().strip() or 0)
            minutes = int(self._m_mins.get().strip() or 0)
        except ValueError:
            messagebox.showerror("Invalid Duration", "Hours and minutes must be whole numbers.")
            return

        total_seconds = hours * 3600 + minutes * 60
        cat_id = self._cat_map.get(self._m_cat.get())
        if cat_id is None:
            messagebox.showerror("Category Missing", "Please pick a valid category.")
            return

        try:
            self._service.log_activity(
                title=self._m_title.get(),
                category_id=cat_id,
                duration_seconds=total_seconds,
                activity_date=date.today(),
                note=self._m_note.get(),
                source="manual",
            )
        except ValidationError as exc:
            messagebox.showerror("Could Not Log Activity", str(exc))
            return

        self._m_title.delete(0, "end")
        self._m_hours.delete(0, "end")
        self._m_mins.delete(0, "end")
        self._m_note.delete(0, "end")
        self._on_saved()

    def _start_or_resume(self) -> None:
        if self._timer.is_active and self._timer.state and self._timer.state.is_paused:
            self._timer.resume()
        else:
            cat_id = self._cat_map.get(self._t_cat.get())
            if cat_id is None:
                messagebox.showerror("Category Missing", "Please pick a valid category.")
                return
            self._timer.start(self._t_title.get(), category_id=cat_id)
        self._sync_timer_controls()

    def _pause_timer(self) -> None:
        self._timer.pause()
        self._sync_timer_controls()

    def _stop_and_save(self) -> None:
        stopped = self._timer.stop_and_clear()
        if stopped is None:
            return
        state, elapsed = stopped
        if elapsed < 1:
            self._sync_timer_controls()
            return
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
            messagebox.showerror("Could Not Save Timer", str(exc))
        self._t_title.delete(0, "end")
        self._sync_timer_controls()
        self._on_saved()

    def _sync_timer_controls(self) -> None:
        if not self._timer.is_active:
            self._clock_label.configure(text="00:00:00")
            self._btn_start.configure(text="Start", state="normal")
            self._btn_pause.configure(state="disabled")
            self._btn_stop.configure(state="disabled")
        elif self._timer.state and self._timer.state.is_paused:
            self._btn_start.configure(text="Resume", state="normal")
            self._btn_pause.configure(state="disabled")
            self._btn_stop.configure(state="normal")
        else:
            self._btn_start.configure(text="Running...", state="disabled")
            self._btn_pause.configure(state="normal")
            self._btn_stop.configure(state="normal")

    def _tick(self) -> None:
        if self._timer.is_active:
            self._clock_label.configure(text=format_clock(self._timer.elapsed_seconds()))
        self.after(500, self._tick)