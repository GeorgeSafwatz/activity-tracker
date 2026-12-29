from __future__ import annotations

from collections.abc import Callable
from datetime import date

import flet as ft

from app.models.activity import Activity
from app.services.activity_service import ActivityService, ValidationError
from app.ui.theme import PRESET_COLORS
from app.utils.time_helpers import format_duration


def open_add_category_dialog(
    page: ft.Page,
    service: ActivityService,
    on_created: Callable[[], None],
) -> None:
    selected_color = {"value": PRESET_COLORS[0]}
    name_field = ft.TextField(label="Category name", hint_text="e.g., Reading, Coding", autofocus=True)
    error_text = ft.Text("", color=ft.Colors.ERROR, size=12)

    swatch_row = ft.Row(spacing=8)

    def rebuild_swatches() -> None:
        swatch_row.controls.clear()
        for color in PRESET_COLORS:
            is_selected = color == selected_color["value"]
            swatch_row.controls.append(
                ft.Container(
                    width=28,
                    height=28,
                    border_radius=14,
                    bgcolor=color,
                    border=ft.border.all(3, ft.Colors.ON_SURFACE) if is_selected else None,
                    on_click=lambda _, c=color: select_color(c),
                    animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
                )
            )
        page.update()

    def select_color(color: str) -> None:
        selected_color["value"] = color
        rebuild_swatches()

    def save(_: ft.ControlEvent) -> None:
        try:
            service.add_category(name_field.value or "", selected_color["value"])
        except ValidationError as exc:
            error_text.value = str(exc)
            page.update()
            return
        page.close(dialog)
        on_created()

    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("New Category", weight=ft.FontWeight.BOLD),
        content=ft.Column(
            [
                name_field,
                ft.Text("Pick a color", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                swatch_row,
                error_text,
            ],
            tight=True,
            spacing=12,
            width=340,
        ),
        actions=[
            ft.TextButton("Cancel", on_click=lambda _: page.close(dialog)),
            ft.FilledButton("Create", on_click=save),
        ],
    )
    rebuild_swatches()
    page.open(dialog)


def open_edit_activity_dialog(
    page: ft.Page,
    activity: Activity,
    service: ActivityService,
    on_saved: Callable[[], None],
) -> None:
    categories = service.list_categories()
    hours, rem = divmod(activity.duration_seconds, 3600)
    minutes = round(rem / 60)

    title_field = ft.TextField(label="Activity name", value=activity.title)
    cat_dropdown = ft.Dropdown(
        label="Category",
        value=str(activity.category_id),
        options=[ft.dropdown.Option(key=str(c.id), text=c.name) for c in categories],
    )
    hours_field = ft.TextField(label="Hours", value=str(hours), width=110, keyboard_type=ft.KeyboardType.NUMBER)
    mins_field = ft.TextField(label="Minutes", value=str(minutes), width=110, keyboard_type=ft.KeyboardType.NUMBER)
    date_field = ft.TextField(label="Date (YYYY-MM-DD)", value=activity.activity_date.isoformat())
    note_field = ft.TextField(label="Note", value=activity.note)
    error_text = ft.Text("", color=ft.Colors.ERROR, size=12)

    def save(_: ft.ControlEvent) -> None:
        try:
            h = int((hours_field.value or "0").strip() or 0)
            m = int((mins_field.value or "0").strip() or 0)
            act_date = date.fromisoformat((date_field.value or "").strip())
            cat_id = int(cat_dropdown.value or activity.category_id)
            service.update_activity(
                activity_id=activity.id,
                title=title_field.value or "",
                category_id=cat_id,
                duration_seconds=h * 3600 + m * 60,
                activity_date=act_date,
                note=note_field.value or "",
            )
        except (ValueError, ValidationError) as exc:
            error_text.value = str(exc)
            page.update()
            return
        page.close(dialog)
        on_saved()

    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Edit Activity", weight=ft.FontWeight.BOLD),
        content=ft.Column(
            [
                title_field,
                cat_dropdown,
                ft.Row([hours_field, mins_field], spacing=12),
                date_field,
                note_field,
                error_text,
            ],
            tight=True,
            spacing=10,
            width=360,
        ),
        actions=[
            ft.TextButton("Cancel", on_click=lambda _: page.close(dialog)),
            ft.FilledButton("Save Changes", on_click=save),
        ],
    )
    page.open(dialog)


def open_timer_recovery_dialog(
    page: ft.Page,
    title: str,
    elapsed_seconds: int,
    on_save: Callable[[], None],
    on_discard: Callable[[], None],
) -> None:
    def handle_save(_: ft.ControlEvent) -> None:
        page.close(dialog)
        on_save()

    def handle_discard(_: ft.ControlEvent) -> None:
        page.close(dialog)
        on_discard()

    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Unfinished Timer Found", weight=ft.FontWeight.BOLD),
        content=ft.Text(
            f'"{title}" was still running with {format_duration(elapsed_seconds)} elapsed.\n'
            "Would you like to save this session to your log?"
        ),
        actions=[
            ft.TextButton("Discard", on_click=handle_discard),
            ft.FilledButton("Save Elapsed Time", on_click=handle_save),
        ],
    )
    page.open(dialog)