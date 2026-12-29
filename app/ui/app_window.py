from __future__ import annotations

from datetime import date

import customtkinter as ctk

from app.config import APP_NAME
from app.services.activity_service import ActivityService
from app.services.analytics_service import AnalyticsService
from app.services.startup_service import StartupService
from app.services.timer_service import TimerService
from app.ui import theme
from app.ui.components.dialogs import TimerRecoveryDialog
from app.ui.views.dashboard_view import DashboardView
from app.ui.views.history_view import HistoryView
from app.ui.views.settings_view import SettingsView
from app.utils.time_helpers import format_clock


class AppWindow(ctk.CTk):
    """Root application window with sidebar navigation and persistent mini-timer."""

    def __init__(
        self,
        activity_service: ActivityService,
        analytics_service: AnalyticsService,
        timer_service: TimerService,
        startup_service: StartupService,
    ) -> None:
        super().__init__()
        self._activity_service = activity_service
        self._analytics = analytics_service
        self._timer = timer_service
        self._startup = startup_service

        ctk.set_appearance_mode(self._startup.settings.theme)
        ctk.set_default_color_theme("blue")

        self.title(APP_NAME) 
        self.minsize(920, 620)
        self._center_window(1140, 720)
        self.configure(fg_color=theme.BG_MAIN)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._content.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        self._content.grid_columnconfigure(0, weight=1)
        self._content.grid_rowconfigure(0, weight=1)

        self._dashboard = DashboardView(
            self._content, activity_service, analytics_service, timer_service, on_data_changed=self._on_data_changed
        )
        self._history = HistoryView(
            self._content, activity_service, analytics_service, on_data_changed=self._on_data_changed
        )
        self._settings = SettingsView(
            self._content,
            activity_service,
            startup_service,
            on_theme_changed=self._apply_theme,
            on_categories_changed=self._on_data_changed,
        )

        self._views = {
            "dashboard": self._dashboard,
            "history": self._history,
            "settings": self._settings,
        }
        self._show_view("dashboard")
        self._update_mini_timer()
        self.after(200, self._check_timer_recovery)

    def _center_window(self, width: int, height: int) -> None:
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = max((sw - width) // 2, 0)
        y = max((sh - height) // 2, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(
            self,
            width=220,
            corner_radius=0,
            fg_color=theme.BG_SIDEBAR,
            border_width=1,
            border_color=theme.BORDER_COLOR,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(
            sidebar,
            text=APP_NAME,
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w", padx=20, pady=(24, 2))

        ctk.CTkLabel(
            sidebar,
            text=date.today().strftime("%b %d, %Y"),
            font=ctk.CTkFont(size=12),
            text_color=theme.TEXT_MUTED,
        ).pack(anchor="w", padx=20, pady=(0, 24))

        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        for key, label in (("dashboard", "Dashboard"), ("history", "History"), ("settings", "Settings")):
            btn = ctk.CTkButton(
                sidebar,
                text=label,
                anchor="w",
                height=38,
                corner_radius=8,
                fg_color="transparent",
                text_color=theme.TEXT_PRIMARY,
                hover_color=theme.BG_SUBTLE,
                command=lambda k=key: self._show_view(k),
            )
            btn.pack(fill="x", padx=14, pady=3)
            self._nav_buttons[key] = btn

        # Persistent mini-timer at bottom of sidebar
        self._mini_timer_card = ctk.CTkFrame(sidebar, fg_color=theme.BG_SUBTLE, corner_radius=10)
        self._mini_timer_title = ctk.CTkLabel(
            self._mini_timer_card,
            text="",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        )
        self._mini_timer_title.pack(fill="x", padx=10, pady=(8, 0))
        self._mini_timer_clock = ctk.CTkLabel(
            self._mini_timer_card,
            text="00:00:00",
            font=ctk.CTkFont(family="Consolas", size=16, weight="bold"),
            text_color=theme.ACCENT,
            anchor="w",
        )
        self._mini_timer_clock.pack(fill="x", padx=10, pady=(0, 8))

    def _show_view(self, key: str) -> None:
        for view in self._views.values():
            view.grid_forget()
        self._views[key].grid(row=0, column=0, sticky="nsew")

        for k, btn in self._nav_buttons.items():
            if k == key:
                btn.configure(fg_color=theme.ACCENT, text_color="#FFFFFF", hover_color=theme.ACCENT_HOVER)
            else:
                btn.configure(fg_color="transparent", text_color=theme.TEXT_PRIMARY, hover_color=theme.BG_SUBTLE)

        if key == "dashboard":
            self._dashboard.refresh()
        elif key == "history":
            self._history.refresh()
        elif key == "settings":
            self._settings.refresh_categories()

    def _on_data_changed(self) -> None:
        self._dashboard.refresh()
        self._history.refresh()
        self._settings.refresh_categories()

    def _apply_theme(self, mode: str) -> None:
        ctk.set_appearance_mode(mode)
        self._dashboard.refresh()
        self._history.refresh()

    def _update_mini_timer(self) -> None:
        if self._timer.is_active and self._timer.state is not None:
            self._mini_timer_title.configure(text=self._timer.state.title[:22])
            self._mini_timer_clock.configure(text=format_clock(self._timer.elapsed_seconds()))
            if not self._mini_timer_card.winfo_ismapped():
                self._mini_timer_card.pack(side="bottom", fill="x", padx=14, pady=16)
        else:
            if self._mini_timer_card.winfo_ismapped():
                self._mini_timer_card.pack_forget()
        self.after(500, self._update_mini_timer)

    def _check_timer_recovery(self) -> None:
        if not self._timer.is_active or self._timer.state is None:
            return
        elapsed = self._timer.elapsed_seconds()
        state = self._timer.state

        def save() -> None:
            stopped = self._timer.stop_and_clear()
            if stopped is not None:
                s, secs = stopped
                self._activity_service.log_activity(
                    title=s.title,
                    category_id=s.category_id,
                    duration_seconds=max(1, min(secs, 24 * 3600)),
                    activity_date=date.today(),
                    note=s.note,
                    source="timer",
                )
                self._on_data_changed()

        def discard() -> None:
            self._timer.discard()

        TimerRecoveryDialog(self, state.title, elapsed, on_save=save, on_discard=discard)