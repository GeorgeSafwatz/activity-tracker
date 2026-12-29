from __future__ import annotations

import flet as ft

PRESET_COLORS = (
    "#3B82F6",  # Blue
    "#10B981",  # Emerald
    "#F59E0B",  # Amber
    "#6366F1",  # Indigo
    "#A855F7",  # Purple
    "#EC4899",  # Pink
    "#14B8A6",  # Teal
    "#64748B",  # Slate
)


def to_theme_mode(setting: str) -> ft.ThemeMode:
    mapping = {
        "dark": ft.ThemeMode.DARK,
        "light": ft.ThemeMode.LIGHT,
        "system": ft.ThemeMode.SYSTEM,
    }
    return mapping.get(setting.lower(), ft.ThemeMode.SYSTEM)


def build_light_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme_seed="#2563EB",
        use_material3=True,
        card_theme=ft.CardTheme(elevation=0),
    )


def build_dark_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme_seed="#3B82F6",
        use_material3=True,
        card_theme=ft.CardTheme(elevation=0),
    )