"""
views/dashboard.py
────────────────────────────────────────────────────────────────────────────
MVC Role : VIEW  (main dashboard shell + multi-page navigation)

Layout
──────
  ┌──────────────────────────────────────────────────────┐
  │  TOP BAR  — app title · role badge · logout          │  row 0  fixed
  ├────────────┬─────────────────────────────────────────┤
  │            │                                         │
  │  SIDEBAR   │         CONTENT AREA                    │  row 1  expands
  │  (≈200px)  │         (fills remainder)               │
  │            │  active page is packed here             │
  └────────────┴─────────────────────────────────────────┘

Pages (each is its own class — move to separate files any time):
  • HomePage        — HUD stat cards + barcode scanner
  • InventoryPage   — product gallery
  • SalesPage       — sales log
  • EmployeesPage   — admin only
  • SettingsPage    — admin only

Role visibility
───────────────
  admin    → all 5 nav buttons
  employee → Dashboard, Inventory, Sales  (Employees + Settings hidden)
────────────────────────────────────────────────────────────────────────────
"""

import sqlite3
import customtkinter as ctk
from datetime import date
from typing import Callable, Optional

# External page — lives in its own file, imported here for the page factory
from views.sales_page import SalesPage
from views.history_page import HistoryPage
from views.employees_page import EmployeesPage
from views.settings_page  import SettingsPage
from translations import tr, set_language, get_language, on_language_change, off_language_change

# ─── Static tokens (mode-independent) ───────────────────────────────────────
ACCENT_BLUE    = "#3B82F6"
ACCENT_HOVER   = "#2563EB"
ACCENT_ACTIVE  = "#1d4ed8"
FONT_MONO      = "Consolas"
FONT_UI        = "Segoe UI"
CARD_RADIUS    = 14
SIDEBAR_W      = 200

# ─── Theme-aware token helper ─────────────────────────────────────────────────
def _t(dark_val: str, light_val: str) -> str:
    """Return the correct token for the current appearance mode."""
    mode = ctk.get_appearance_mode().lower()
    return light_val if mode == "light" else dark_val


def _theme():
    """Return a dict of all theme tokens for the current mode."""
    light = ctk.get_appearance_mode().lower() == "light"
    return {
        # Backgrounds
        "BG_DEEP":        "#f0f4f8" if light else "#060d1a",
        "BG_TOPBAR":      "#ffffff" if light else "#080e1c",
        "BG_SIDEBAR":     "#ffffff" if light else "#0a0f1e",
        "BG_SIDEBAR_BDR": "#e2e8f0" if light else "#1e3a5a",
        "BG_CONTENT":     "#f0f4f8" if light else "#080f1e",
        "HUD_BG":         "#f8fafc" if light else "#0a0f1e",
        # Stat card backgrounds (white with colored borders in light)
        "CARD_NAVY":      "#ffffff" if light else "#1e293b",
        "CARD_EMERALD":   "#ffffff" if light else "#064e3b",
        "CARD_MAROON":    "#ffffff" if light else "#7f1d1d",
        "GLASS_LIGHT":    "#f1f5f9" if light else "#1e3a5a",
        "GLASS_GREEN":    "#f0fdf4" if light else "#0d6b50",
        "GLASS_RED":      "#fff1f2" if light else "#a12828",
        # Borders (match reference: blue/yellow/red/green)
        "BORDER_NAVY":    "#3B82F6" if light else "#2d4a6b",
        "BORDER_GREEN":   "#10b981" if light else "#0f9d72",
        "BORDER_RED":     "#ef4444" if light else "#c0392b",
        "BORDER_AMBER":   "#f59e0b" if light else "#d97706",
        # Nav
        "NAV_BTN_NORMAL": "#f8fafc" if light else "#111827",
        "NAV_BTN_HOVER":  "#e2e8f0" if light else "#1e293b",
        "NAV_BTN_BORDER": "#e2e8f0" if light else "#1e3a5a",
        # Text
        "FG_PRIMARY":     "#0f172a" if light else "#e2e8f0",
        "FG_MUTED":       "#64748b" if light else "#94a3b8",
        "FG_DIM":         "#94a3b8" if light else "#475569",
        "FG_LABEL":       "#64748b" if light else "#94a3b8",
        "FG_VALUE":       "#0f172a" if light else "#e2e8f0",
        "FG_ALERT_SAFE":  "#059669" if light else "#34d399",
        "FG_ALERT_WARN":  "#dc2626" if light else "#f87171",
        "FG_ACCENT_G":    "#059669" if light else "#6ee7b7",
        "FG_ACCENT_N":    "#2563EB" if light else "#93c5fd",
        "FG_ACCENT_A":    "#d97706" if light else "#fcd34d",
        # Entries
        "ENTRY_BG":       "#f8fafc" if light else "#0f172a",
        "ENTRY_BORDER":   "#cbd5e1" if light else "#334155",
        # Toast
        "TOAST_SUCCESS_BG":     "#f0fdf4" if light else "#064e3b",
        "TOAST_SUCCESS_BORDER": "#10b981" if light else "#0f9d72",
        "TOAST_SUCCESS_FG":     "#065f46" if light else "#6ee7b7",
        "TOAST_ERROR_BG":       "#fff1f2" if light else "#7f1d1d",
        "TOAST_ERROR_BORDER":   "#ef4444" if light else "#c0392b",
        "TOAST_ERROR_FG":       "#991b1b" if light else "#f87171",
        # Body panels
        "BG_PANEL":       "#ffffff" if light else "#0d1626",
        "BG_ROW_A":       "#f8fafc" if light else "#0d1828",
        "BG_ROW_B":       "#f1f5f9" if light else "#0a1525",
        "BG_HDR_ROW":     "#e2e8f0" if light else "#111e30",
        "BORDER_PANEL":   "#e2e8f0" if light else "#1e3a5a",
    }


# Convenience accessors — these read current mode each time they're used
def _BG_DEEP():        return _theme()["BG_DEEP"]
def _BG_TOPBAR():      return _theme()["BG_TOPBAR"]
def _BG_SIDEBAR():     return _theme()["BG_SIDEBAR"]
def _BG_SIDEBAR_BDR(): return _theme()["BG_SIDEBAR_BDR"]
def _BG_CONTENT():     return _theme()["BG_CONTENT"]
def _FG_PRIMARY():     return _theme()["FG_PRIMARY"]
def _FG_MUTED():       return _theme()["FG_MUTED"]

# Keep static aliases for backward compat with parts of code that set once
BG_DEEP        = "#060d1a"
BG_TOPBAR      = "#080e1c"
BG_SIDEBAR     = "#0a0f1e"
BG_SIDEBAR_BDR = "#1e3a5a"
BG_CONTENT     = "#080f1e"
HUD_BG         = "#0a0f1e"
CARD_NAVY      = "#1e293b"
CARD_EMERALD   = "#064e3b"
CARD_MAROON    = "#7f1d1d"
GLASS_LIGHT    = "#1e3a5a"
GLASS_GREEN    = "#0d6b50"
GLASS_RED      = "#a12828"
BORDER_NAVY    = "#2d4a6b"
BORDER_GREEN   = "#0f9d72"
BORDER_RED     = "#c0392b"
NAV_BTN_NORMAL = "#111827"
NAV_BTN_HOVER  = "#1e293b"
NAV_BTN_BORDER = "#1e3a5a"
FG_PRIMARY     = "#e2e8f0"
FG_MUTED       = "#94a3b8"
FG_LABEL       = "#94a3b8"
FG_VALUE       = "#e2e8f0"
FG_ALERT_SAFE  = "#34d399"
FG_ALERT_WARN  = "#f87171"
FG_ACCENT_G    = "#6ee7b7"
FG_ACCENT_N    = "#93c5fd"
ENTRY_BG       = "#0f172a"
ENTRY_BORDER   = "#334155"
TOAST_SUCCESS_BG     = "#064e3b"
TOAST_SUCCESS_BORDER = "#0f9d72"
TOAST_SUCCESS_FG     = "#6ee7b7"
TOAST_ERROR_BG       = "#7f1d1d"
TOAST_ERROR_BORDER   = "#c0392b"
TOAST_ERROR_FG       = "#f87171"
SIDEBAR_W      = 200


# ─── Font helpers ─────────────────────────────────────────────────────────────
def _mono(size: int, bold: bool = True) -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_MONO, size=size,
                       weight="bold" if bold else "normal")

def _ui(size: int, bold: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_UI, size=size,
                       weight="bold" if bold else "normal")

def _fmt_currency(v: float) -> str:
    return f"{v:,.0f} DA"


# ══════════════════════════════════════════════════════════════════════════════
#  SHARED WIDGET — stat card used on HomePage
# ══════════════════════════════════════════════════════════════════════════════

class _StatCard(ctk.CTkFrame):
    """
    Theme-aware KPI card.
    In light mode: white card, colored border, large value, muted sub-text.
    In dark mode:  glass-morphism dark card.
    """

    def __init__(self, parent, icon, label,
                 card_bg, glass_bg, border_color,
                 value_color=None, **kw):
        th = _theme()
        light = ctk.get_appearance_mode().lower() == "light"

        # In light mode override all backgrounds to white/light
        actual_bg     = th["CARD_NAVY"]    if not light else "#ffffff"
        actual_glass  = th["GLASS_LIGHT"]  if not light else "#f8fafc"
        actual_border = border_color  # keep caller's border (blue/green/red/amber)
        actual_val_col = value_color if value_color else th["FG_VALUE"]

        super().__init__(parent, fg_color=actual_bg,
                         corner_radius=CARD_RADIUS,
                         border_width=2 if light else 1,
                         border_color=actual_border, **kw)
        self._value_color  = actual_val_col
        self._border_color = actual_border
        self._light        = light

        glass = ctk.CTkFrame(self, fg_color=actual_glass,
                             corner_radius=CARD_RADIUS - 2, border_width=0)
        glass.pack(fill="both", expand=True, padx=6, pady=6)
        glass.grid_columnconfigure(1, weight=1)
        glass.grid_rowconfigure(0, weight=1)

        # Icon badge (colored circle in light, plain in dark)
        if light:
            # Pick a soft tinted bg matching the border color
            _icon_tints = {
                "#3B82F6": "#dbeafe",  # blue
                "#10b981": "#d1fae5",  # green
                "#ef4444": "#fee2e2",  # red
                "#f59e0b": "#fef3c7",  # amber
                "#2d4a6b": "#dbeafe",  # navy fallback
                "#0f9d72": "#d1fae5",  # emerald fallback
                "#c0392b": "#fee2e2",  # maroon fallback
            }
            _tint = _icon_tints.get(actual_border, "#e2e8f0")
            icon_bg = ctk.CTkFrame(glass, fg_color=_tint,
                                   width=46, height=46, corner_radius=12)
            icon_bg.grid(row=0, column=0, padx=(14, 8), pady=12, sticky="ns")
            icon_bg.pack_propagate(False)
            ctk.CTkLabel(icon_bg, text=icon,
                         font=ctk.CTkFont(size=22),
                         text_color=actual_border).pack(expand=True)
        else:
            ctk.CTkLabel(glass, text=icon, font=ctk.CTkFont(size=32),
                         text_color=th["FG_VALUE"], width=52
                         ).grid(row=0, column=0, padx=(14, 4),
                                pady=10, sticky="ns")

        txt = ctk.CTkFrame(glass, fg_color="transparent")
        txt.grid(row=0, column=1, sticky="nsew", padx=(4, 14), pady=10)

        self._lbl_label = ctk.CTkLabel(
            txt, text=label,
            font=_ui(10, bold=True) if light else _ui(11),
            text_color=th["FG_MUTED"], anchor="w")
        self._lbl_label.grid(row=0, column=0, sticky="w")

        self._val = ctk.CTkLabel(
            txt, text="—",
            font=_mono(24) if light else _mono(22),
            text_color=actual_val_col if not light else actual_border,
            anchor="w")
        self._val.grid(row=1, column=0, sticky="w", pady=(2, 0))

        self._sub = ctk.CTkLabel(
            txt, text="",
            font=_ui(10), text_color=th["FG_MUTED"], anchor="w")
        self._sub.grid(row=2, column=0, sticky="w")

        if not light:
            ctk.CTkFrame(self, height=2, fg_color=actual_border,
                         corner_radius=0
                         ).pack(side="bottom", fill="x", padx=CARD_RADIUS)

    def set_value(self, text: str, sub: str = "", alert: bool = False):
        th = _theme()
        light = ctk.get_appearance_mode().lower() == "light"
        if alert:
            color = th["FG_ALERT_WARN"]
        elif light:
            color = self._border_color
        else:
            color = self._value_color
        self._val.configure(text=text, text_color=color)
        self._sub.configure(text=sub)


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE CLASSES  — self-contained; move each to its own file any time
# ══════════════════════════════════════════════════════════════════════════════

class HomePage(ctk.CTkFrame):
    """
    Modern dashboard home page.
    ─────────────────────────────────────────────────────────────
    Row 0  — 4 KPI stat cards (full width)
    Row 1  — Left: recent sales table  |  Right: low-stock alerts
    Row 2  — Quick-sell barcode bar (collapsed at bottom)
    ─────────────────────────────────────────────────────────────
    Public API: refresh() · show_toast(msg, success) · focus_barcode()
    """

    TOAST_DURATION = 3000

    def __init__(self, parent, db_manager, **kw):
        super().__init__(parent, fg_color=_theme()["BG_CONTENT"], corner_radius=0, **kw)
        self._db        = db_manager
        self._toast_job = None
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_kpi_strip()
        self._build_body()
        self._build_toast()
        self.refresh()

    # ── KPI strip ─────────────────────────────────────────────────────────
    def _build_kpi_strip(self):
        strip = ctk.CTkFrame(self, fg_color=_theme()["HUD_BG"], corner_radius=0, height=110)
        strip.grid(row=0, column=0, sticky="ew")
        strip.pack_propagate(False)

        inner = ctk.CTkFrame(strip, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=10)
        for i in range(4):
            inner.grid_columnconfigure(i, weight=1)
        inner.grid_rowconfigure(0, weight=1)

        th = _theme()
        self._card_value   = _StatCard(inner, "💰", tr("TOTAL STOCK VALUE"),
            th["CARD_NAVY"],    th["GLASS_LIGHT"], th["BORDER_NAVY"],  th["FG_ACCENT_N"])
        self._card_revenue = _StatCard(inner, "📈", tr("TODAY'S REVENUE"),
            th["CARD_EMERALD"], th["GLASS_GREEN"], th["BORDER_GREEN"], th["FG_ACCENT_G"])
        self._card_alerts  = _StatCard(inner, "⚠️", tr("ACTIVE ALERTS"),
            th["CARD_MAROON"],  th["GLASS_RED"],   th["BORDER_AMBER"], th["FG_ALERT_WARN"])
        self._card_products = _StatCard(inner, "📦", tr("TOTAL PRODUCTS"),
            th["CARD_NAVY"],    th["GLASS_LIGHT"], th["BORDER_GREEN"], th["FG_ACCENT_G"])

        self._card_value.grid(   row=0, column=0, sticky="nsew", padx=(0, 5))
        self._card_revenue.grid( row=0, column=1, sticky="nsew", padx=5)
        self._card_alerts.grid(  row=0, column=2, sticky="nsew", padx=5)
        self._card_products.grid(row=0, column=3, sticky="nsew", padx=(5, 0))

    # ── Body: recent sales + low stock ────────────────────────────────────
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=16, pady=12)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(0, weight=1)

        # ── Left: Recent Sales ────────────────────────────────────────────
        left = ctk.CTkFrame(body, fg_color=_theme()["BG_PANEL"],
                            corner_radius=12, border_width=1,
                            border_color=_theme()["BORDER_PANEL"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        # Header
        lhdr = ctk.CTkFrame(left, fg_color="transparent")
        lhdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 6))
        ctk.CTkLabel(lhdr, text="🕒  Recent Sales",
                     font=_ui(13, bold=True),
                     text_color=_theme()["FG_PRIMARY"], anchor="w").pack(side="left")
        self._lbl_today_units = ctk.CTkLabel(
            lhdr, text="", font=_ui(11),
            text_color=_theme()["FG_ACCENT_G"], anchor="e")
        self._lbl_today_units.pack(side="right")

        # Column headers
        cols_frame = ctk.CTkFrame(left, fg_color=_theme()["BG_HDR_ROW"], corner_radius=0)
        cols_frame.grid(row=1, column=0, sticky="ew", padx=0)
        for ci, (txt, w) in enumerate([
                ("Product", 160), ("Size", 55), ("Color", 70),
                ("Qty", 40), ("Total", 85)]):
            ctk.CTkLabel(cols_frame, text=txt, width=w,
                         font=_ui(9, bold=True),
                         text_color=FG_MUTED, anchor="w"
                         ).grid(row=0, column=ci,
                                padx=(14 if ci == 0 else 2, 4),
                                pady=6, sticky="w")

        # Rows container
        self._sales_frame = ctk.CTkScrollableFrame(
            left, fg_color="transparent",
            scrollbar_button_color=BORDER_NAVY)
        self._sales_frame.grid(row=2, column=0, sticky="nsew", padx=0, pady=0)
        self._sales_frame.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(2, weight=1)

        # ── Right: Low Stock Alerts ───────────────────────────────────────
        right = ctk.CTkFrame(body, fg_color=_theme()["BG_PANEL"],
                             corner_radius=12, border_width=1,
                             border_color=_theme()["BORDER_PANEL"])
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        rhdr = ctk.CTkFrame(right, fg_color="transparent")
        rhdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 6))
        ctk.CTkLabel(rhdr, text="⚠️  Low Stock",
                     font=_ui(13, bold=True),
                     text_color=_theme()["FG_PRIMARY"], anchor="w").pack(side="left")
        self._lbl_low_count = ctk.CTkLabel(
            rhdr, text="", font=_ui(11),
            text_color=_theme()["FG_ALERT_WARN"], anchor="e")
        self._lbl_low_count.pack(side="right")

        self._stock_frame = ctk.CTkScrollableFrame(
            right, fg_color="transparent",
            scrollbar_button_color=BORDER_NAVY)
        self._stock_frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self._stock_frame.grid_columnconfigure(0, weight=1)

    # ── Toast ─────────────────────────────────────────────────────────────
    def _build_toast(self):
        self._toast = ctk.CTkFrame(
            self, fg_color=TOAST_SUCCESS_BG, corner_radius=12,
            border_width=1, border_color=TOAST_SUCCESS_BORDER, width=340)
        self._toast_icon = ctk.CTkLabel(
            self._toast, text="✔", font=ctk.CTkFont(size=22),
            text_color=TOAST_SUCCESS_FG, width=36)
        self._toast_icon.pack(side="left", padx=(14, 4), pady=14)
        self._toast_msg = ctk.CTkLabel(
            self._toast, text="", font=_ui(13),
            text_color=TOAST_SUCCESS_FG, anchor="w", wraplength=260)
        self._toast_msg.pack(side="left", fill="x", expand=True,
                             padx=(0, 14), pady=14)

    # ── Refresh ───────────────────────────────────────────────────────────
    def refresh(self):
        try:
            m = self._db.get_dashboard_metrics()
        except Exception:
            m = {"total_value": 0, "today_revenue": 0, "low_stock_count": 0,
                 "total_products": 0, "today_units": 0,
                 "recent_sales": [], "low_stock_items": []}

        # KPI cards
        self._card_value.set_value(
            _fmt_currency(m["total_value"]),
            sub=f"{m['total_products']} products")
        self._card_revenue.set_value(
            _fmt_currency(m["today_revenue"]),
            sub=f"{m['today_units']} unit(s) today")
        n = m["low_stock_count"]
        self._card_alerts.set_value(
            text=f"{n}  item{'s' if n != 1 else ''}",
            sub="All stock healthy" if not n else "running low",
            alert=n > 0)
        self._card_products.set_value(
            str(m["total_products"]),
            sub=date.today().strftime("%d %b %Y"))

        # Today units badge
        self._lbl_today_units.configure(
            text=f"{m['today_units']} sold today")

        # Recent sales rows
        for w in self._sales_frame.winfo_children():
            w.destroy()
        if not m["recent_sales"]:
            ctk.CTkLabel(self._sales_frame,
                         text="No sales yet today.",
                         font=_ui(12), text_color=_theme()["FG_MUTED"]
                         ).pack(pady=30)
        else:
            for ri, s in enumerate(m["recent_sales"]):
                _th = _theme(); bg = _th["BG_ROW_A"] if ri % 2 == 0 else _th["BG_ROW_B"]
                row = ctk.CTkFrame(self._sales_frame,
                                   fg_color=bg, corner_radius=0)
                row.pack(fill="x")
                try:
                    from datetime import datetime
                    dt = datetime.strptime(s["date"][:16], "%Y-%m-%d %H:%M")
                    dt_str = dt.strftime("%d %b  %H:%M")
                except Exception:
                    dt_str = s["date"][:16]
                _th2 = _theme()
                cells = [
                    (s["name"],        160, _th2["FG_PRIMARY"]),
                    (s["size"],         55, _th2["FG_MUTED"]),
                    (s["color"],        70, _th2["FG_MUTED"]),
                    (str(s["qty"]),     40, _th2["FG_ACCENT_N"]),
                    (f"{s['total']:,.0f}", 85, _th2["FG_ACCENT_G"]),
                ]
                for ci, (val, w, fg) in enumerate(cells):
                    ctk.CTkLabel(
                        row, text=val, width=w,
                        font=_ui(11), text_color=fg, anchor="w"
                    ).grid(row=0, column=ci,
                           padx=(14 if ci == 0 else 2, 4),
                           pady=5, sticky="w")

        # Low stock list
        self._lbl_low_count.configure(
            text=f"{n} alert{'s' if n != 1 else ''}")
        for w in self._stock_frame.winfo_children():
            w.destroy()
        if not m["low_stock_items"]:
            ctk.CTkLabel(self._stock_frame,
                         text="✅  All stock healthy!",
                         font=_ui(12), text_color=_theme()["FG_ACCENT_G"]
                         ).pack(pady=30)
        else:
            for item in m["low_stock_items"]:
                qty = item["qty"]
                color = "#ef4444" if qty <= 2 else "#f59e0b"
                card = ctk.CTkFrame(self._stock_frame,
                                    fg_color=_theme()["BG_PANEL"],
                                    corner_radius=8,
                                    border_width=1,
                                    border_color=_theme()["BORDER_PANEL"])
                card.pack(fill="x", pady=3)
                card.grid_columnconfigure(1, weight=1)

                # Qty badge
                badge = ctk.CTkFrame(card, fg_color=color,
                                     width=36, height=36, corner_radius=8)
                badge.grid(row=0, column=0, padx=(10, 8), pady=8)
                badge.pack_propagate(False)
                ctk.CTkLabel(badge, text=str(qty),
                             font=_ui(12, bold=True),
                             text_color="#fff").pack(expand=True)

                info = ctk.CTkFrame(card, fg_color="transparent")
                info.grid(row=0, column=1, sticky="w", pady=8)
                ctk.CTkLabel(info, text=item["name"],
                             font=_ui(12, bold=True),
                             text_color=_theme()["FG_PRIMARY"], anchor="w"
                             ).pack(anchor="w")
                ctk.CTkLabel(info,
                             text=f"{item['size']}  ·  {item['color']}",
                             font=_ui(10), text_color=_theme()["FG_MUTED"],
                             anchor="w").pack(anchor="w")

    # ── Public API ────────────────────────────────────────────────────────

    def show_toast(self, message: str, success: bool = True):
        if self._toast_job:
            self.after_cancel(self._toast_job)
        bg     = TOAST_SUCCESS_BG     if success else TOAST_ERROR_BG
        border = TOAST_SUCCESS_BORDER if success else TOAST_ERROR_BORDER
        fg     = TOAST_SUCCESS_FG     if success else TOAST_ERROR_FG
        self._toast.configure(fg_color=bg, border_color=border)
        self._toast_icon.configure(text="✔" if success else "✕", text_color=fg)
        self._toast_msg.configure(text=message, text_color=fg)
        self._toast.place(relx=1.0, rely=1.0, anchor="se", x=-20, y=-60)
        self._toast.lift()
        self._toast_job = self.after(self.TOAST_DURATION,
                                     lambda: self._toast.place_forget())


class InventoryPage(ctk.CTkFrame):
    """
    Product gallery / Inventory page.

    Tries to load views.product_gallery.ProductGallery automatically.
    Shows a clear placeholder until that module exists.

    To wire the real gallery:
        Create  views/product_gallery.py  and export a class ProductGallery
        that accepts (parent, conn, db_manager, role) keyword args.
    """

    def __init__(self, parent, db_conn, db_manager, role, **kw):
        super().__init__(parent, fg_color=BG_CONTENT, corner_radius=0, **kw)
        self._conn = db_conn
        self._db   = db_manager
        self._role = role
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build()

    def _build(self):
        try:
            from views.product_gallery import ProductGallery  # type: ignore
            gal = ProductGallery(
                self, conn=self._conn,
                db_manager=self._db, role=self._role)
            gal.grid(row=0, column=0, sticky="nsew")
        except ImportError:
            _PlaceholderPage(self,
                icon="📦", title="Inventory",
                hint="Your product gallery will appear here.\n"
                     "Create  views/product_gallery.py  and export ProductGallery."
            ).grid(row=0, column=0)





# ─── _PlaceholderPage ─────────────────────────────────────────────────────────
class _PlaceholderPage(ctk.CTkFrame):
    """
    Centred icon + title + hint text.
    Used by any page whose real content is not yet implemented.
    """

    def __init__(self, parent, icon: str, title: str, hint: str, **kw):
        super().__init__(parent, fg_color="transparent", **kw)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        wrap = ctk.CTkFrame(self, fg_color="transparent")
        wrap.grid(row=0, column=0)

        ctk.CTkLabel(wrap, text=icon,
                     font=ctk.CTkFont(size=56)).pack(pady=(0, 8))
        ctk.CTkLabel(wrap, text=title,
                     font=_mono(22), text_color=FG_PRIMARY).pack()
        ctk.CTkLabel(wrap, text=hint, font=_ui(13),
                     text_color=FG_MUTED, justify="center").pack(pady=(10, 0))


# ══════════════════════════════════════════════════════════════════════════════
#  DASHBOARD SHELL  — assembles topbar + sidebar + content area
# ══════════════════════════════════════════════════════════════════════════════

class DashboardView(ctk.CTkFrame):
    """
    Top-level dashboard shell.

    Builds the persistent top bar and sidebar, then manages which page
    occupies the right content area via show_page(key).

    Parameters
    ----------
    parent       : ctk.CTk
    db_conn      : sqlite3.Connection
    db_manager   : DatabaseManager
    role         : 'admin' | 'employee'
    on_logout    : Callable[[], None]
    """

    # (key, icon, label, admin_only)
    _NAV_ITEMS = [
        ("home",      "🏠", tr("nav_dashboard"),  False),
        ("inventory", "📦", tr("nav_inventory"),  False),
        ("sales",     "📊", tr("nav_sales"),      False),
        ("history",   "🕓", tr("nav_history"),    False),
        ("employees", "👥", tr("nav_employees"),  True),
        ("settings",  "⚙️", tr("nav_settings"),   True),
    ]

    def __init__(self, parent: ctk.CTk,
                 db_conn: sqlite3.Connection,
                 db_manager,
                 role: str,
                 on_logout: Callable[[], None],
                 **kw):
        super().__init__(parent, fg_color=_theme()["BG_DEEP"], corner_radius=0, **kw)
        self._conn         = db_conn
        self._db           = db_manager
        self._role         = role
        self._on_logout    = on_logout
        self._current_user = "admin"   # updated by login handoff
        self._active_page = None   # currently visible page widget
        self._active_key  = ""     # key string of current page
        self._nav_btns    = {}     # key → CTkButton
        self._page_cache  = {}     # key → page widget (lazy-initialised)

        self.grid_rowconfigure(0, weight=0)   # top bar  — fixed height
        self.grid_rowconfigure(1, weight=1)   # body     — expands
        self.grid_columnconfigure(0, weight=1)

        self._build_topbar()
        self._build_body()

        # Default page + barcode focus
        self.show_page("home")

        # Live language refresh
        on_language_change(self._relabel)
        self.bind("<Destroy>", lambda _e: off_language_change(self._relabel))

    # ── Top bar ────────────────────────────────────────────────────────────
    def _build_topbar(self):
        bar = ctk.CTkFrame(self, fg_color=_theme()["BG_TOPBAR"],
                           corner_radius=0, height=52)
        bar.grid(row=0, column=0, sticky="ew")
        bar.pack_propagate(False)

        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16)

        # App title (left)
        self._lbl_app_title = ctk.CTkLabel(
            inner, text="👗  " + tr("app_title"),
            font=_mono(15, bold=True), text_color=FG_PRIMARY)
        self._lbl_app_title.pack(side="left")

        # Role badge (left, after title)
        badge_bg = "#1d4ed8" if self._role == "admin" else "#065f46"
        ctk.CTkLabel(inner, text=f"  {self._role.upper()}  ",
                     font=_ui(10, bold=True), text_color="#bfdbfe",
                     fg_color=badge_bg, corner_radius=6
                     ).pack(side="left", padx=(10, 0))

        # Right-side action buttons
        self._btn_logout = ctk.CTkButton(
            inner, text=tr("Logout"), width=110, height=34,
            fg_color="#7f1d1d", hover_color="#991b1b",
            font=_ui(12), command=self._on_logout)
        self._btn_logout.pack(side="right", padx=(6, 0))

        self._btn_topbar_refresh = ctk.CTkButton(
            inner, text=tr("Refresh"), width=100, height=34,
            fg_color="#1e293b", hover_color="#2d4a6b",
            font=_ui(12), command=self._on_refresh)
        self._btn_topbar_refresh.pack(side="right", padx=(6, 0))

        if self._role == "admin":
            self._btn_add_product = ctk.CTkButton(
                inner, text=tr("Add Product"), width=130, height=34,
                fg_color=ACCENT_BLUE, hover_color=ACCENT_HOVER,
                font=_ui(12, bold=True),
                command=self._open_add_product)
            self._btn_add_product.pack(side="right", padx=(6, 0))

    # ── Body: sidebar + content ────────────────────────────────────────────
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color=_theme()["BG_CONTENT"])
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=0)   # sidebar — fixed pixel width
        body.grid_columnconfigure(1, weight=1)   # content — takes rest

        self._build_sidebar(body)
        self._build_content_area(body)

    # ── Sidebar ────────────────────────────────────────────────────────────
    def _build_sidebar(self, parent):
        _th_s = _theme()
        sidebar = ctk.CTkFrame(
            parent,
            fg_color=_th_s["BG_SIDEBAR"],
            corner_radius=0,
            border_width=1,
            border_color=_th_s["BG_SIDEBAR_BDR"],
            width=SIDEBAR_W,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.pack_propagate(False)
        sidebar.grid_propagate(False)

        # ── Logo block ────────────────────────────────────────────────────
        logo_strip = ctk.CTkFrame(sidebar, fg_color=_theme()["BG_SIDEBAR"],
                                  corner_radius=0, height=80)
        logo_strip.pack(fill="x")
        logo_strip.pack_propagate(False)

        logo_shell = ctk.CTkFrame(logo_strip, fg_color=ACCENT_BLUE,
                                  width=44, height=44, corner_radius=12)
        logo_shell.place(relx=0.5, rely=0.5, anchor="center")
        logo_shell.pack_propagate(False)
        ctk.CTkLabel(logo_shell, text="👗",
                     font=ctk.CTkFont(size=22)).pack(expand=True)

        # ── Divider ───────────────────────────────────────────────────────
        ctk.CTkFrame(sidebar, height=1, fg_color=_theme()["BG_SIDEBAR_BDR"],
                     corner_radius=0).pack(fill="x")

        # ── Section label ──────────────────────────────────────────────────
        self._lbl_nav = ctk.CTkLabel(
            sidebar, text=tr("NAVIGATION"),
            font=_ui(9, bold=True), text_color="#475569")
        self._lbl_nav.pack(anchor="w", padx=16, pady=(14, 4))

        # ── Nav buttons (role-filtered) ────────────────────────────────────
        for key, icon, label, admin_only in self._NAV_ITEMS:
            if admin_only and self._role != "admin":
                continue

            btn = ctk.CTkButton(
                sidebar,
                text=f"  {icon}   {label}",
                anchor="w",
                width=SIDEBAR_W - 24,
                height=42,
                fg_color=_theme()["NAV_BTN_NORMAL"],
                hover_color=_theme()["NAV_BTN_HOVER"],
                border_width=1,
                border_color=_theme()["NAV_BTN_BORDER"],
                text_color=_theme()["FG_MUTED"],
                font=_ui(13),
                corner_radius=8,
                command=lambda k=key: self.show_page(k),
            )
            btn.pack(padx=12, pady=3)
            self._nav_btns[key] = btn
            # store icon so relabel can reconstruct text
            if not hasattr(self, "_nav_icons"):
                self._nav_icons = {}
            self._nav_icons[key] = icon

        # ── Version watermark (bottom) ────────────────────────────────────
        self._lbl_version = ctk.CTkLabel(
            sidebar, text=tr("version_watermark"),
            font=_ui(9), text_color=_theme()["FG_DIM"])
        self._lbl_version.pack(side="bottom", pady=14)

    # ── Content area ───────────────────────────────────────────────────────
    def _build_content_area(self, parent):
        self._content = ctk.CTkFrame(parent, fg_color=_theme()["BG_CONTENT"],
                                     corner_radius=0)
        self._content.grid(row=0, column=1, sticky="nsew")
        self._content.grid_rowconfigure(0, weight=1)
        self._content.grid_columnconfigure(0, weight=1)

    # ── Page factory (lazy initialisation + caching) ───────────────────────
    def _get_page(self, key: str) -> ctk.CTkFrame:
        """
        Return the page widget for *key*.
        Pages are created once on first access and cached so they
        preserve their internal state across navigations.
        """
        if key not in self._page_cache:
            if key == "home":
                self._page_cache[key] = HomePage(
                    self._content, db_manager=self._db)
            elif key == "inventory":
                self._page_cache[key] = InventoryPage(
                    self._content, db_conn=self._conn,
                    db_manager=self._db, role=self._role)
            elif key == "sales":
                self._page_cache[key] = SalesPage(
                    self._content,
                    db_manager=self._db)
            elif key == "history":
                self._page_cache[key] = HistoryPage(
                    self._content, db_manager=self._db)
            elif key == "employees":
                self._page_cache[key] = EmployeesPage(
                    self._content, db_manager=self._db)
            elif key == "settings":
                self._page_cache[key] = SettingsPage(
                    self._content, db_manager=self._db,
                    current_user=getattr(self, "_current_user", "admin"))
            else:
                raise ValueError(f"Unknown page key: '{key}'")

        return self._page_cache[key]

    # ── Public navigation API ──────────────────────────────────────────────
    def show_page(self, page_name: str):
        """
        Switch the content area to *page_name*.

        Steps
        ─────
        1. Hide the current page (pack_forget keeps its state alive).
        2. Style the old sidebar button as inactive.
        3. Style the new sidebar button as active (blue fill + bright text).
        4. Show (pack) the new page in the content area.
        """
        if page_name == self._active_key:
            return   # already on this page — nothing to do

        # 1 — hide old page
        if self._active_page is not None:
            self._active_page.pack_forget()

        # 2 — de-activate old sidebar button
        if self._active_key in self._nav_btns:
            self._nav_btns[self._active_key].configure(
                fg_color=_theme()["NAV_BTN_NORMAL"],
                text_color=_theme()["FG_MUTED"],
                border_color=_theme()["NAV_BTN_BORDER"],
            )

        # 3 — activate new sidebar button
        if page_name in self._nav_btns:
            self._nav_btns[page_name].configure(
                fg_color=ACCENT_ACTIVE,
                text_color='#ffffff',
                border_color=ACCENT_BLUE,
            )

        # 4 — show new page
        page = self._get_page(page_name)
        page.pack(fill="both", expand=True)

        self._active_page = page
        self._active_key  = page_name


    # ── Internal helpers ───────────────────────────────────────────────────
    def _on_refresh(self):
        """Delegate refresh to the active page if it supports it."""
        page = self._page_cache.get(self._active_key)
        if page and hasattr(page, "refresh"):
            page.refresh()


    def _relabel(self):
        """Called when the language or theme changes — updates every persistent widget."""
        th = _theme()
        # Rebuild root and topbar bg
        try:
            self.configure(fg_color=th["BG_DEEP"])
        except Exception:
            pass
        if hasattr(self, "_lbl_app_title"):
            self._lbl_app_title.configure(text="👗  " + tr("app_title"))
        if hasattr(self, "_btn_logout"):
            self._btn_logout.configure(text=tr("Logout"))
        if hasattr(self, "_btn_topbar_refresh"):
            self._btn_topbar_refresh.configure(text=tr("Refresh"))
        if hasattr(self, "_btn_add_product"):
            self._btn_add_product.configure(text=tr("Add Product"))
        if hasattr(self, "_lbl_nav"):
            self._lbl_nav.configure(text=tr("NAVIGATION"))
        if hasattr(self, "_lbl_version"):
            self._lbl_version.configure(text=tr("version_watermark"))
        # Nav buttons
        nav_keys = {
            "home":      "nav_dashboard",
            "inventory": "nav_inventory",
            "sales":     "nav_sales",
            "history":   "nav_history",
            "employees": "nav_employees",
            "settings":  "nav_settings",
        }
        icons = getattr(self, "_nav_icons", {})
        for key, tr_key in nav_keys.items():
            btn = self._nav_btns.get(key)
            if btn:
                icon = icons.get(key, "  ")
                btn.configure(text=f"  {icon}   {tr(tr_key)}")
        # Propagate to cached pages
        for page in self._page_cache.values():
            if hasattr(page, "_relabel"):
                try:
                    page._relabel()
                except Exception:
                    pass

    def _open_add_product(self):
        from views.add_product_window import AddProductWindow
        AddProductWindow(
            self,
            db_manager=self._db,
            on_save_callback=self._on_refresh,
        )