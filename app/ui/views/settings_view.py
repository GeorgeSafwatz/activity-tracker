from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.config import DATA_DIR, DB_PATH
from app.services.activity_service import ActivityService
from app.services.startup_service import StartupService
from app.ui import theme
from app.ui.components.dialogs import AddCategoryDialog


class SettingsView(ctk.CTkScrollableFrame):
    """Settings screen for Windows startup, theme, categories, and CSV export."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        activity_service: ActivityService,
        startup_service: StartupService,
        on_theme_changed: Callable[[str], None],
        on_categories_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self._activity_service = activity_service
        self._startup = startup_service
        self._on_theme_changed = on_theme_changed
        self._on_categories_changed = on_categories_changed

        ctk.CTkLabel(
            self,
            text="Settings",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w", pady=(0, 14))

        self._build_startup_card()
        self._build_categories_card()
        self._build_backup_card()
        self.refresh_categories()

    def _make_card(self, title: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_COLOR,
        )
        card.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w", padx=18, pady=(14, 10))
        return card

    def _build_startup_card(self) -> None:
        card = self._make_card("Startup & Appearance")

        self._startup_var = ctk.BooleanVar(value=self._startup.settings.launch_on_startup)
        ctk.CTkSwitch(
            card,
            text="Launch DayTracker automatically when Windows starts",
            variable=self._startup_var,
            command=self._toggle_startup,
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w", padx=18, pady=(0, 14))

        theme_row = ctk.CTkFrame(card, fg_color="transparent")
        theme_row.pack(fill="x", padx=18, pady=(0, 16))
        ctk.CTkLabel(theme_row, text="Appearance Theme", text_color=theme.TEXT_MUTED).pack(side="left")

        seg = ctk.CTkSegmentedButton(
            theme_row,
            values=["System", "Dark", "Light"],
            command=self._change_theme,
        )
        seg.set(self._startup.settings.theme.capitalize())
        seg.pack(side="right")

    def _build_categories_card(self) -> None:
        card = self._make_card("Categories Manager")
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(0, 10))
        ctk.CTkLabel(
            top,
            text="Manage default and custom activity categories.",
            text_color=theme.TEXT_MUTED,
        ).pack(side="left")
        ctk.CTkButton(
            top,
            text="+ Add Category",
            width=130,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            command=self._open_add_category,
        ).pack(side="right")

        self._cat_list = ctk.CTkFrame(card, fg_color="transparent")
        self._cat_list.pack(fill="x", padx=18, pady=(0, 14))

    def _build_backup_card(self) -> None:
        card = self._make_card("Data & Backup")
        ctk.CTkLabel(
            card,
            text=f"Local database: {DB_PATH}",
            text_color=theme.TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w", padx=18, pady=(0, 12))

        btns = ctk.CTkFrame(card, fg_color="transparent")
        btns.pack(fill="x", padx=18, pady=(0, 16))
        ctk.CTkButton(
            btns,
            text="Export to CSV",
            width=140,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            command=self._export_csv,
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            btns,
            text="Open Data Folder",
            width=150,
            fg_color=theme.BG_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            hover_color=theme.BORDER_COLOR,
            command=self._open_data_folder,
        ).pack(side="left")

    def refresh_categories(self) -> None:
        for child in self._cat_list.winfo_children():
            child.destroy()

        for cat in self._activity_service.list_categories():
            row = ctk.CTkFrame(self._cat_list, fg_color=theme.BG_SUBTLE, corner_radius=8)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text="●", text_color=cat.color, font=ctk.CTkFont(size=14)).pack(
                side="left", padx=(10, 8), pady=7
            )
            ctk.CTkLabel(
                row,
                text=cat.name,
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=theme.TEXT_PRIMARY,
            ).pack(side="left")
            if cat.is_default:
                ctk.CTkLabel(row, text="Default", font=ctk.CTkFont(size=11), text_color=theme.TEXT_MUTED).pack(
                    side="right", padx=12
                )
            else:
                ctk.CTkButton(
                    row,
                    text="Delete",
                    width=64,
                    height=24,
                    font=ctk.CTkFont(size=11),
                    fg_color="transparent",
                    border_width=1,
                    border_color=theme.DANGER,
                    text_color=theme.DANGER,
                    command=lambda c_id=cat.id, c_name=cat.name: self._delete_category(c_id, c_name),
                ).pack(side="right", padx=8)

    def _open_add_category(self) -> None:
        def on_created(_) -> None:
            self.refresh_categories()
            self._on_categories_changed()

        AddCategoryDialog(self, self._activity_service, on_created=on_created)

    def _delete_category(self, category_id: int, name: str) -> None:
        if not self._activity_service.delete_category(category_id):
            messagebox.showwarning(
                "Category In Use",
                f"Cannot delete \"{name}\" because existing activities still use it.",
            )
            return
        self.refresh_categories()
        self._on_categories_changed()

    def _toggle_startup(self) -> None:
        enabled = bool(self._startup_var.get())
        self._startup.set_launch_on_startup(enabled)

    def _change_theme(self, value: str) -> None:
        mode = value.lower()
        self._startup.set_theme(mode)
        self._on_theme_changed(mode)

    def _export_csv(self) -> None:
        target = filedialog.asksaveasfilename(
            title="Export DayTracker Activities",
            defaultextension=".csv",
            initialfile="daytracker_export.csv",
            filetypes=[("CSV files", "*.csv")],
        )
        if not target:
            return
        count = self._activity_service.export_to_csv(Path(target))
        messagebox.showinfo("Export Complete", f"Exported {count} activities to:\n{target}")

    @staticmethod
    def _open_data_folder() -> None:
        if sys.platform == "win32":
            os.startfile(DATA_DIR)  # type: ignore[attr-defined]