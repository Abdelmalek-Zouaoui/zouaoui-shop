"""
theme.py
────────────────────────────────────────────────────────────────────────────
Shared theme palette for all views.

Usage in any view:
    from theme import th, ACCENT

    ctk.CTkFrame(parent, fg_color=th("BG_PAGE"))
    ctk.CTkLabel(parent, text_color=th("FG_PRIMARY"))

th(key) reads ctk.get_appearance_mode() each call so colors always
reflect the current mode — no restart needed.
────────────────────────────────────────────────────────────────────────────
"""

import customtkinter as ctk

# ── Mode-independent constants ────────────────────────────────────────────────
ACCENT       = "#3B82F6"
ACCENT_HV    = "#2563EB"
ACCENT_ACTIVE= "#1d4ed8"
FONT_UI      = "Segoe UI"
FONT_MONO    = "Consolas"

# ── Full palette ──────────────────────────────────────────────────────────────
_DARK = {
    # Page / structure
    "BG_PAGE":       "#080f1e",
    "BG_HEADER":     "#0a1220",
    "BG_TOPBAR":     "#080e1c",
    "BG_SIDEBAR":    "#0f172a",       # slightly lighter than pure black
    "BG_SIDEBAR_BDR":"#1e3a5a",
    "BG_CONTENT":    "#080f1e",
    "BG_CARD":       "#1e293b",
    "BG_CARD2":      "#0d1626",
    "BG_ROW_A":      "#0d1828",
    "BG_ROW_B":      "#0a1525",
    "BG_HDR_ROW":    "#111e30",
    "BG_ENTRY":      "#0f172a",
    "BG_ROW":        "#162032",
    # Borders
    "BORDER":        "#1e3a5a",
    "BORDER_LIGHT":  "#243d57",
    "BORDER_INPUT":  "#334155",
    # Text
    "FG_PRIMARY":    "#e2e8f0",
    "FG_MUTED":      "#94a3b8",
    "FG_DIM":        "#475569",
    # Accents
    "GREEN":         "#10b981",
    "GREEN_HV":      "#059669",
    "GREEN_FG":      "#34d399",
    "AMBER":         "#f59e0b",
    "AMBER_FG":      "#fcd34d",
    "RED_BG":        "#7f1d1d",
    "RED_HV":        "#ef4444",
    "RED_FG":        "#f87171",
    "BLUE_FG":       "#93c5fd",
    # Nav buttons
    "NAV_NORMAL":    "#111827",
    "NAV_HOVER":     "#1e293b",
    "NAV_BORDER":    "#1e3a5a",
    "NAV_FG":        "#94a3b8",
    # Misc
    "SECTION_LABEL": "#475569",
    "BADGE_ADMIN_BG":"#1d4ed8",
    "BADGE_EMP_BG":  "#065f46",
}

_LIGHT = {
    # Page / structure
    "BG_PAGE":       "#f0f4f8",
    "BG_HEADER":     "#ffffff",
    "BG_TOPBAR":     "#ffffff",
    "BG_SIDEBAR":    "#1e3a5a",       # deep blue sidebar in light mode
    "BG_SIDEBAR_BDR":"#2d5280",
    "BG_CONTENT":    "#f0f4f8",
    "BG_CARD":       "#ffffff",
    "BG_CARD2":      "#ffffff",
    "BG_ROW_A":      "#f8fafc",
    "BG_ROW_B":      "#f1f5f9",
    "BG_HDR_ROW":    "#e2e8f0",
    "BG_ENTRY":      "#f8fafc",
    "BG_ROW":        "#f1f5f9",
    # Borders
    "BORDER":        "#e2e8f0",
    "BORDER_LIGHT":  "#cbd5e1",
    "BORDER_INPUT":  "#cbd5e1",
    # Text
    "FG_PRIMARY":    "#0f172a",
    "FG_MUTED":      "#64748b",
    "FG_DIM":        "#94a3b8",
    # Accents
    "GREEN":         "#10b981",
    "GREEN_HV":      "#059669",
    "GREEN_FG":      "#059669",
    "AMBER":         "#f59e0b",
    "AMBER_FG":      "#d97706",
    "RED_BG":        "#fee2e2",
    "RED_HV":        "#ef4444",
    "RED_FG":        "#dc2626",
    "BLUE_FG":       "#2563EB",
    # Nav buttons (on deep blue sidebar)
    "NAV_NORMAL":    "transparent",
    "NAV_HOVER":     "#2d5280",
    "NAV_BORDER":    "#2d5280",
    "NAV_FG":        "#e2e8f0",       # light text on dark sidebar
    # Misc
    "SECTION_LABEL": "#94a3b8",
    "BADGE_ADMIN_BG":"#1d4ed8",
    "BADGE_EMP_BG":  "#065f46",
}


def th(key: str) -> str:
    """Return the color for *key* in the current appearance mode."""
    light = ctk.get_appearance_mode().lower() == "light"
    palette = _LIGHT if light else _DARK
    return palette.get(key, _DARK.get(key, "#ff00ff"))   # magenta = missing key


def is_light() -> bool:
    return ctk.get_appearance_mode().lower() == "light"