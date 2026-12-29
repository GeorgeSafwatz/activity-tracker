from __future__ import annotations

import customtkinter as ctk

# (light_hex, dark_hex) tuples used directly by CustomTkinter
BG_MAIN = ("#F4F5F7", "#181A1F")
BG_SIDEBAR = ("#FFFFFF", "#1E2028")
BG_CARD = ("#FFFFFF", "#22252D")
BG_SUBTLE = ("#EEF0F4", "#2B2F3A")
BORDER_COLOR = ("#E5E7EB", "#323642")

TEXT_PRIMARY = ("#111827", "#F3F4F6")
TEXT_MUTED = ("#6B7280", "#9CA3AF")

ACCENT = ("#2563EB", "#3B82F6")
ACCENT_HOVER = ("#1D4ED8", "#2563EB")
DANGER = ("#DC2626", "#EF4444")
DANGER_HOVER = ("#B91C1C", "#DC2626")
SUCCESS = ("#059669", "#10B981")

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


def is_dark_mode() -> bool:
    return ctk.get_appearance_mode().lower() == "dark"


def chart_palette() -> dict[str, str]:
    """Return hex colors matching the current appearance mode for Matplotlib."""
    if is_dark_mode():
        return {
            "bg": "#22252D",
            "text": "#F3F4F6",
            "muted": "#9CA3AF",
            "grid": "#323642",
            "bar": "#3B82F6",
        }
    return {
        "bg": "#FFFFFF",
        "text": "#111827",
        "muted": "#6B7280",
        "grid": "#E5E7EB",
        "bar": "#2563EB",
    }