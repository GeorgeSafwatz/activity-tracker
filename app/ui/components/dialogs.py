from __future__ import annotations

from collections.abc import Callable
from datetime import date
from tkinter import messagebox

import customtkinter as ctk

from app.models.activity import Activity
from app.models.category import Category
from app.services.activity_service import ActivityService, ValidationError
from app.ui import theme
from app.utils.time_helpers import format_duration


class AddCategoryDialog(ctk.CTkToplevel):
    """Modal dialog for creating a new custom category."""

    def __init__(
        self,
        parent: ctk.CTk | ctk.CTkFrame | ctk.CTkScrollableFrame,
        activity_service: ActivityService,
        on_created: Callable[[Category], None],
    ) -> None:
        super().__init__(parent)
        self._service = activity_service
        self._on_created = on_created
        self._selected_color = theme.PRESET_COLORS[0]

        self.title("Add Category")
        self.geometry("360x250")
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color=theme.BG_CARD)

        ctk.CTkLabel(
            self,
            text="New Category",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w", padx=20, pady=(18, 10))

        self._name_entry = ctk.CTkEntry(self, placeholder_text="e.g., Reading, Gaming, Coding")
        self._name_entry.pack(fill="x", padx=20, pady=(0, 14))
        self._name_entry.focus()

        ctk.CTkLabel(
            self,
            text="Pick a color",
            font=ctk.CTkFont(size=12),
            text_color=theme.TEXT_MUTED,
        ).pack(anchor="w", padx=20, pady=(0, 6))

        swatch_frame = ctk.CTkFrame(self, fg_color="transparent")
        swatch_frame.pack(anchor="w", padx=20, pady=(0, 18))

        self._swatches: list[tuple[str, ctk.CTkButton]] = []
        for color in theme.PRESET_COLORS:
            btn = ctk.CTkButton(
                swatch_frame,
                text="",
                width=28,
                height=28,
                corner_radius=14,
                fg_color=color,
                hover_color=color,
                border_width=2,
                border_color=theme.TEXT_PRIMARY if color == self._selected_color else color,
                command=lambda c=color: self._select_color(c),
            )
            btn.pack(side="left", padx=(0, 8))
            self._swatches.append((color, btn))

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(0, 16))
        ctk.CTkButton(
            actions,
            text="Cancel",
            fg_color=theme.BG_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            hover_color=theme.BORDER_COLOR,
            width=100,
            command=self.destroy,
        ).pack(side="left")
        ctk.CTkButton(
            actions,
            text="Create",
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            width=120,
            command=self._save,
        ).pack(side="right")

    def _select_color(self, color: str) -> None:
        self._selected_color = color
        for c, btn in self._swatches:
            btn.configure(border_color=theme.TEXT_PRIMARY if c == color else c)

    def _save(self) -> None:
        try:
            category = self._service.add_category(self._name_entry.get(), self._selected_color)
        except ValidationError as exc:
            messagebox.showerror("Invalid Category", str(exc), parent=self)
            return
        self._on_created(category)
        self.destroy()


class EditActivityDialog(ctk.CTkToplevel):
    """Modal dialog for editing an existing activity entry."""

    def __init__(
        self,
        parent: ctk.CTk | ctk.CTkFrame | ctk.CTkScrollableFrame,
        activity: Activity,
        activity_service: ActivityService,
        on_saved: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self._activity = activity
        self._service = activity_service
        self._on_saved = on_saved
        self._categories = self._service.list_categories()
        self._cat_map = {c.name: c.id for c in self._categories}

        self.title("Edit Activity")
        self.geometry("420x390")
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color=theme.BG_CARD)

        ctk.CTkLabel(
            self,
            text="Edit Activity",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w", padx=20, pady=(18, 12))

        self._title_entry = ctk.CTkEntry(self, placeholder_text="Activity name")
        self._title_entry.insert(0, activity.title)
        self._title_entry.pack(fill="x", padx=20, pady=(0, 10))

        self._cat_menu = ctk.CTkOptionMenu(self, values=list(self._cat_map.keys()))
        self._cat_menu.set(activity.category_name)
        self._cat_menu.pack(fill="x", padx=20, pady=(0, 10))

        dur_frame = ctk.CTkFrame(self, fg_color="transparent")
        dur_frame.pack(fill="x", padx=20, pady=(0, 10))
        hours, rem = divmod(activity.duration_seconds, 3600)
        minutes = round(rem / 60)

        self._hours_entry = ctk.CTkEntry(dur_frame, width=100, placeholder_text="Hours")
        self._hours_entry.insert(0, str(hours))
        self._hours_entry.pack(side="left", padx=(0, 8))
        ctk.CTkLabel(dur_frame, text="hr", text_color=theme.TEXT_MUTED).pack(side="left", padx=(0, 16))

        self._mins_entry = ctk.CTkEntry(dur_frame, width=100, placeholder_text="Minutes")
        self._mins_entry.insert(0, str(minutes))
        self._mins_entry.pack(side="left", padx=(0, 8))
        ctk.CTkLabel(dur_frame, text="min", text_color=theme.TEXT_MUTED).pack(side="left")

        self._date_entry = ctk.CTkEntry(self, placeholder_text="YYYY-MM-DD")
        self._date_entry.insert(0, activity.activity_date.isoformat())
        self._date_entry.pack(fill="x", padx=20, pady=(0, 10))

        self._note_entry = ctk.CTkEntry(self, placeholder_text="Optional note")
        self._note_entry.insert(0, activity.note)
        self._note_entry.pack(fill="x", padx=20, pady=(0, 18))

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(0, 16))
        ctk.CTkButton(
            actions,
            text="Cancel",
            fg_color=theme.BG_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            hover_color=theme.BORDER_COLOR,
            width=100,
            command=self.destroy,
        ).pack(side="left")
        ctk.CTkButton(
            actions,
            text="Save Changes",
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            width=140,
            command=self._save,
        ).pack(side="right")

    def _save(self) -> None:
        try:
            hours = int(self._hours_entry.get().strip() or 0)
            minutes = int(self._mins_entry.get().strip() or 0)
            total_seconds = hours * 3600 + minutes * 60
            act_date = date.fromisoformat(self._date_entry.get().strip())
        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                "Enter whole numbers for hours/minutes and YYYY-MM-DD for the date.",
                parent=self,
            )
            return

        cat_id = self._cat_map.get(self._cat_menu.get())
        if cat_id is None:
            messagebox.showerror("Invalid Category", "Please select a valid category.", parent=self)
            return

        try:
            self._service.update_activity(
                activity_id=self._activity.id,
                title=self._title_entry.get(),
                category_id=cat_id,
                duration_seconds=total_seconds,
                activity_date=act_date,
                note=self._note_entry.get(),
            )
        except ValidationError as exc:
            messagebox.showerror("Validation Error", str(exc), parent=self)
            return

        self._on_saved()
        self.destroy()


class TimerRecoveryDialog(ctk.CTkToplevel):
    """Shown on startup if a live timer was left active across a shutdown/crash."""

    def __init__(
        self,
        parent: ctk.CTk,
        title: str,
        elapsed_seconds: int,
        on_save: Callable[[], None],
        on_discard: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self._on_save = on_save
        self._on_discard = on_discard

        self.title("Recover Active Timer")
        self.geometry("420x210")
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color=theme.BG_CARD)

        ctk.CTkLabel(
            self,
            text="Unfinished Timer Found",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w", padx=20, pady=(18, 8))

        ctk.CTkLabel(
            self,
            text=(
                f"\"{title}\" was still active with {format_duration(elapsed_seconds)} elapsed.\n"
                "Would you like to save this session to your log?"
            ),
            justify="left",
            wraplength=380,
            text_color=theme.TEXT_MUTED,
        ).pack(anchor="w", padx=20, pady=(0, 20))

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(0, 16))
        ctk.CTkButton(
            actions,
            text="Discard",
            fg_color=theme.DANGER,
            hover_color=theme.DANGER_HOVER,
            width=110,
            command=self._discard,
        ).pack(side="left")
        ctk.CTkButton(
            actions,
            text="Save Elapsed Time",
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            width=160,
            command=self._save,
        ).pack(side="right")

    def _save(self) -> None:
        self._on_save()
        self.destroy()

    def _discard(self) -> None:
        self._on_discard()
        self.destroy()