from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path

import flet as ft

from app.config import DATA_DIR, DB_PATH
from app.services.activity_service import ActivityService
from app.services.startup_service import StartupService
from app.ui.components.dialogs import open_add_category_dialog


class SettingsView(ft.Column):
    """Settings view for startup toggle, theme mode, categories, and CSV export."""

    def __init__(
        self,
        page: ft.Page,
        activity_service: ActivityService,
        startup_service: StartupService,
        on_theme_changed: Callable[[str], None],
        on_categories_changed: Callable[[], None],
    ) -> None:
        super().__init__(expand=True, scroll=ft.ScrollMode.AUTO, spacing=16)
        self._page_ref = page
        self._service = activity_service
        self._startup = startup_service
        self._on_theme_changed = on_theme_changed
        self._on_categories_changed = on_categories_changed

        self._file_picker = ft.FilePicker(on_result=self._on_export_selected)
        page.overlay.append(self._file_picker)

        self._startup_switch = ft.Switch(
            label="Launch DayTracker automatically when Windows starts",
            value=self._startup.settings.launch_on_startup,
            on_change=lambda e: self._startup.set_launch_on_startup(bool(e.control.value)),
        )
        self._theme_seg = ft.SegmentedButton(
            selected={self._startup.settings.theme},
            allow_multiple_selection=False,
            segments=[
                ft.Segment(value="system", label=ft.Text("Follow Windows")),
                ft.Segment(value="dark", label=ft.Text("Dark")),
                ft.Segment(value="light", label=ft.Text("Light")),
            ],
            on_change=self._change_theme,
        )
        self._cat_list = ft.Column(spacing=8)

        self.controls = [
            ft.Text("Settings", size=26, weight=ft.FontWeight.BOLD),
            self._card(
                "Startup & Appearance",
                [
                    self._startup_switch,
                    ft.Row(
                        [ft.Text("Theme", size=14), self._theme_seg],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ],
            ),
            self._card(
                "Categories Manager",
                [
                    ft.Row(
                        [
                            ft.Text("Default and custom activity categories", size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.FilledButton(
                                "Add Category",
                                icon=ft.Icons.ADD_ROUNDED,
                                on_click=lambda _: open_add_category_dialog(
                                    self._page_ref, self._service, on_created=self._on_categories_changed
                                ),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    self._cat_list,
                ],
            ),
            self._card(
                "Data & Backup",
                [
                    ft.Text(f"Local database: {DB_PATH}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Row(
                        [
                            ft.FilledButton(
                                "Export to CSV",
                                icon=ft.Icons.DOWNLOAD_ROUNDED,
                                on_click=lambda _: self._file_picker.save_file(
                                    dialog_title="Export DayTracker Activities",
                                    file_name="daytracker_export.csv",
                                    allowed_extensions=["csv"],
                                ),
                            ),
                            ft.OutlinedButton(
                                "Open Data Folder",
                                icon=ft.Icons.FOLDER_OPEN_ROUNDED,
                                on_click=lambda _: self._open_data_folder(),
                            ),
                        ],
                        spacing=10,
                    ),
                ],
            ),
        ]
        self.refresh()

    @staticmethod
    def _card(title: str, children: list[ft.Control]) -> ft.Container:
        return ft.Container(
            padding=20,
            border_radius=16,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
            content=ft.Column([ft.Text(title, size=16, weight=ft.FontWeight.W_600), *children], spacing=14),
        )

    def _change_theme(self, _: ft.ControlEvent) -> None:
        mode = next(iter(self._theme_seg.selected), "system")
        self._startup.set_theme(mode)
        self._on_theme_changed(mode)

    def _on_export_selected(self, e: ft.FilePickerResultEvent) -> None:
        if not e.path:
            return
        count = self._service.export_to_csv(Path(e.path))
        self._page_ref.open(ft.SnackBar(ft.Text(f"Exported {count} activities to CSV.")))

    @staticmethod
    def _open_data_folder() -> None:
        if sys.platform == "win32":
            os.startfile(DATA_DIR)  # type: ignore[attr-defined]

    def _delete_category(self, category_id: int, name: str) -> None:
        if not self._service.delete_category(category_id):
            self._page_ref.open(
                ft.SnackBar(ft.Text(f'Cannot delete "{name}" because activities still use it.'))
            )
            return
        self._on_categories_changed()

    def refresh(self) -> None:
        self._cat_list.controls = [
            ft.Container(
                padding=ft.padding.symmetric(horizontal=12, vertical=8),
                border_radius=10,
                bgcolor=ft.Colors.SURFACE,
                border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Row(
                    [
                        ft.Container(width=10, height=10, border_radius=5, bgcolor=cat.color),
                        ft.Text(cat.name, size=13, weight=ft.FontWeight.W_600, expand=True),
                        ft.Text("Default", size=11, color=ft.Colors.ON_SURFACE_VARIANT)
                        if cat.is_default
                        else ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                            icon_size=18,
                            icon_color=ft.Colors.ERROR,
                            on_click=lambda _, c=cat: self._delete_category(c.id, c.name),
                        ),
                    ],
                    spacing=8,
                ),
            )
            for cat in self._service.list_categories()
        ]