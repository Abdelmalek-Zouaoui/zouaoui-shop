"""
views/history_page.py
────────────────────────────────────────────────────────────────────────────
HistoryPage  —  Sales history viewer (last N days).

Layout
──────
  ┌──────────────────────────────────────────────────────────────────────┐
  │  HEADER  title · day-range selector · search box · refresh          │
  ├──────────────────────────────────────────────────────────────────────┤
  │  STAT CARDS  Revenue  ·  Units Sold  ·  Best Seller  ·  Avg/Sale   │
  ├──────────────────────────────────────────────────────────────────────┤
  │                                                                      │
  │  TABLE   Date & Time · Product · Category · Size · Color · Qty ·   │
  │          Unit Price · Total                                          │
  │  (scrollable, alternating rows, 40 rows/page)                        │
  │                                                                      │
  ├──────────────────────────────────────────────────────────────────────┤
  │  PAGINATION  ◀ Prev   Page X / Y  (N sales)   Next ▶               │
  └──────────────────────────────────────────────────────────────────────┘
"""

import customtkinter as ctk
from app_theme import th, ACCENT, ACCENT_HV, is_light, FONT_UI, FONT_MONO
from datetime import datetime
from translations import tr

# ── Design tokens ─────────────────────────────────────────────────────────────


PAGE_SIZE = 40


def _ui(size, bold=False):
    return ctk.CTkFont(family=FONT_UI, size=size,
                       weight="bold" if bold else "normal")

def _mono(size):
    return ctk.CTkFont(family=FONT_MONO, size=size, weight="bold")

def _fmt_money(v):
    return f"{v:,.0f} DA"

def _fmt_dt(raw: str) -> str:
    try:
        dt = datetime.strptime(raw[:16], "%Y-%m-%d %H:%M")
        return dt.strftime("%d %b %Y  %H:%M")
    except Exception:
        return raw[:16]


# ─────────────────────────────────────────────────────────────────────────────
class HistoryPage(ctk.CTkFrame):
    """
    Sales history page.  Wired into DashboardView as key "history".

    Constructor matches dashboard page factory:
        HistoryPage(parent, db_manager=db)
    """

    DAY_OPTIONS = [7, 15, 30, 60, 90]

    def __init__(self, parent, db_manager=None, **kw):
        super().__init__(parent, fg_color=th("BG_PAGE"), corner_radius=0, **kw)
        self._db         = db_manager
        self._days       = 15
        self._page       = 0
        self._total_rows = 0
        self._search_job = None

        self.grid_rowconfigure(0, weight=0)   # header
        self.grid_rowconfigure(1, weight=0)   # stat cards
        self.grid_rowconfigure(2, weight=1)   # table
        self.grid_rowconfigure(3, weight=0)   # pagination
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_stat_cards()
        self._build_table()
        self._build_pagination()
        self.refresh()
        from translations import on_language_change, off_language_change
        on_language_change(self._relabel)
        self.bind('<Destroy>', lambda _e: off_language_change(self._relabel))

    # ── Header ────────────────────────────────────────────────────────────────

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=th("BG_HEADER"), corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(2, weight=1)

        # Title
        ctk.CTkLabel(
            hdr, text=tr("Sales History"),
            font=_ui(18, bold=True), text_color=th("FG_PRIMARY"), anchor="w"
        ).grid(row=0, column=0, padx=(20, 20), pady=16, sticky="w")

        # Day-range segmented button
        self._seg = ctk.CTkSegmentedButton(
            hdr,
            values=[f"{d}d" for d in self.DAY_OPTIONS],
            command=self._on_range,
            font=_ui(12),
            selected_color=ACCENT,
            selected_hover_color=ACCENT_HV,
            height=36,
        )
        self._seg.set(f"{self._days}d")
        self._seg.grid(row=0, column=1, padx=(0, 16), pady=16)

        # Search box
        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", self._on_search)
        ctk.CTkEntry(
            hdr, textvariable=self._search_var,
            placeholder_text=tr("Search history"),
            height=36, width=300,
            fg_color=th("BG_ENTRY"), border_color=th("BORDER_INPUT"), border_width=1,
            text_color=th("FG_PRIMARY"), font=_ui(12),
            placeholder_text_color=th("FG_MUTED"),
        ).grid(row=0, column=2, padx=(0, 12), pady=16, sticky="w")

        # Refresh button
        ctk.CTkButton(
            hdr, text="⟳  Refresh", width=100, height=36,
            fg_color=ACCENT, hover_color=ACCENT_HV,
            font=_ui(12, bold=True), corner_radius=8,
            command=self.refresh,
        ).grid(row=0, column=3, padx=(0, 20), pady=16)

    # ── Stat cards ────────────────────────────────────────────────────────────

    def _build_stat_cards(self):
        strip = ctk.CTkFrame(self, fg_color="transparent")
        strip.grid(row=1, column=0, sticky="ew", padx=16, pady=(10, 0))
        for i in range(4):
            strip.grid_columnconfigure(i, weight=1)

        def card(col, icon, label, color):
            c = ctk.CTkFrame(strip, fg_color=th("BG_CARD"), corner_radius=10,
                           border_width=1, border_color=th("BORDER"))
            c.grid(row=0, column=col, sticky="ew", padx=5, pady=4)
            inner = ctk.CTkFrame(c, fg_color="transparent")
            inner.pack(fill="x", padx=14, pady=10)
            ctk.CTkLabel(inner, text=f"{icon}  {label}",
                         font=_ui(9, bold=True), text_color=th("FG_MUTED"),
                         anchor="w").pack(anchor="w")
            lbl = ctk.CTkLabel(inner, text="—", font=_mono(19),
                               text_color=color, anchor="w")
            lbl.pack(anchor="w", pady=(3, 0))
            return lbl

        self._lbl_rev   = card(0, "💰", tr("TOTAL REVENUE"),  th("GREEN_FG"))
        self._lbl_units = card(1, "📦", tr("UNITS SOLD"),      th("BLUE_FG"))
        self._lbl_best  = card(2, "🏆", tr("BEST SELLER"),     th("AMBER_FG"))
        self._lbl_avg   = card(3, "📈", tr("AVG PER SALE"),    th("GREEN_FG"))

    # ── Table ─────────────────────────────────────────────────────────────────

    # Column definitions: (header text, pixel width, data key, right-align)
    @property
    def _COLS(self):
        return [
            (tr("Date & Time"),   165, "sale_date",      False),
            (tr("Product"),       185, "product_name",   False),
            (tr("Category"),      105, "category",       False),
            (tr("Size"),           60, "size",           False),
            (tr("Color"),          85, "color",          False),
            (tr("Qty"),            45, "quantity_sold",  True),
            (tr("Unit (DA)"),      95, "unit_price",     True),
            (tr("Total (DA)"),    105, "total_price",    True),
        ]

    def _build_table(self):
        wrapper = ctk.CTkFrame(self, fg_color="transparent")
        wrapper.grid(row=2, column=0, sticky="nsew", padx=16, pady=10)
        wrapper.grid_rowconfigure(1, weight=1)
        wrapper.grid_columnconfigure(0, weight=1)

        # Fixed column header row
        hdr = ctk.CTkFrame(wrapper, fg_color=th("BG_HDR_ROW"), corner_radius=8,
                           border_width=1, border_color=th("BORDER"))
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 2))

        for ci, (txt, w, _, right) in enumerate(self._COLS):
            ctk.CTkLabel(
                hdr, text=txt, width=w,
                font=_ui(10, bold=True),
                text_color=th("FG_MUTED"),
                anchor="e" if right else "w",
            ).grid(row=0, column=ci,
                   padx=(14 if ci == 0 else 2, 6),
                   pady=8, sticky="e" if right else "w")

        # Scrollable body
        self._body = ctk.CTkScrollableFrame(
            wrapper, fg_color="transparent",
            scrollbar_button_color=th("BORDER"),
            scrollbar_button_hover_color=ACCENT)
        self._body.grid(row=1, column=0, sticky="nsew")
        self._body.grid_columnconfigure(0, weight=1)

    def _clear_rows(self):
        for w in self._body.winfo_children():
            w.destroy()

    def _populate_rows(self, rows: list):
        self._clear_rows()

        if not rows:
            ctk.CTkLabel(
                self._body,
                text=tr("No sales found"),
                font=_ui(13), text_color=th("FG_MUTED"),
            ).pack(expand=True, pady=50)
            return

        for ri, row in enumerate(rows):
            bg = th("BG_ROW_A") if ri % 2 == 0 else th("BG_ROW_B")
            fr = ctk.CTkFrame(self._body, fg_color=bg, corner_radius=0)
            fr.grid(row=ri, column=0, sticky="ew")

            # Compute unit price from total / qty  (not stored separately)
            qty   = row.get("quantity_sold") or 1
            total = row.get("total_price")   or 0.0
            unit  = total / qty if qty else 0.0

            values = {
                "sale_date":     _fmt_dt(row.get("sale_date", "")),
                "product_name":  row.get("product_name") or "—",
                "category":      row.get("category")     or "—",
                "size":          row.get("size")         or "—",
                "color":         row.get("color")        or "—",
                "quantity_sold": str(qty),
                "unit_price":    f"{unit:,.0f}",
                "total_price":   f"{total:,.0f}",
            }

            for ci, (_, w, key, right) in enumerate(self._COLS):
                val = values[key]
                # Colour coding
                if key == "total_price":
                    fg = th("GREEN_FG")
                elif key == "quantity_sold":
                    fg = th("BLUE_FG")
                else:
                    fg = th("FG_PRIMARY")

                ctk.CTkLabel(
                    fr, text=val, width=w,
                    font=_ui(11), text_color=fg,
                    anchor="e" if right else "w",
                ).grid(row=0, column=ci,
                       padx=(14 if ci == 0 else 2, 6),
                       pady=5, sticky="e" if right else "w")

    # ── Pagination ────────────────────────────────────────────────────────────

    def _build_pagination(self):
        bar = ctk.CTkFrame(self, fg_color=th("BG_HEADER"), corner_radius=0)
        bar.grid(row=3, column=0, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        self._btn_prev = ctk.CTkButton(
            bar, text="◀  Prev", width=100, height=32,
            fg_color=th("BG_CARD"), hover_color=th("BORDER"),
            font=_ui(12), corner_radius=6,
            command=self._prev_page)
        self._btn_prev.grid(row=0, column=0, padx=(16, 6), pady=10)

        self._lbl_page = ctk.CTkLabel(
            bar, text="Page 1 / 1",
            font=_ui(12), text_color=th("FG_MUTED"))
        self._lbl_page.grid(row=0, column=1)

        self._btn_next = ctk.CTkButton(
            bar, text="Next  ▶", width=100, height=32,
            fg_color=th("BG_CARD"), hover_color=th("BORDER"),
            font=_ui(12), corner_radius=6,
            command=self._next_page)
        self._btn_next.grid(row=0, column=2, padx=(6, 16), pady=10)

    # ── Data refresh ──────────────────────────────────────────────────────────

    def refresh(self):
        if self._db is None:
            return

        search = self._search_var.get() \
            if hasattr(self, "_search_var") else ""

        # ── Stat cards ────────────────────────────────────────────────
        s = self._db.get_sales_summary(days=self._days)
        self._lbl_rev.configure(text=_fmt_money(s["total_revenue"]))
        self._lbl_units.configure(text=str(s["total_units"]))
        best = s["best_seller"]
        self._lbl_best.configure(
            text=best[:22] + "…" if len(best) > 22 else best)
        units = s["total_units"] or 1
        avg   = s["total_revenue"] / units
        self._lbl_avg.configure(text=_fmt_money(avg))

        # ── Table ─────────────────────────────────────────────────────
        self._total_rows = self._db.count_sales_history(
            days=self._days, search=search)
        total_pages = max(1, -(-self._total_rows // PAGE_SIZE))
        self._page  = min(self._page, total_pages - 1)

        rows = self._db.get_sales_history(
            days=self._days, search=search,
            page=self._page, page_size=PAGE_SIZE)
        self._populate_rows(rows)

        # ── Pagination label & button states ──────────────────────────
        self._lbl_page.configure(
            text=f"Page {self._page + 1} / {total_pages}"
                 f"   ·   {self._total_rows} sale(s)")
        self._btn_prev.configure(
            state="normal" if self._page > 0 else "disabled",
            fg_color=ACCENT if self._page > 0 else th("BG_CARD"))
        self._btn_next.configure(
            state="normal" if self._page < total_pages - 1 else "disabled",
            fg_color=ACCENT if self._page < total_pages - 1 else th("BG_CARD"))

    # ── Event handlers ────────────────────────────────────────────────────────

    def _relabel(self):
        """Live language update — reconfigure all stored widget text."""
        if hasattr(self, '_lbl_title'):
            self._lbl_title.configure(text=tr('Sales History'))
        if hasattr(self, '_search_var'):
            # Re-run refresh so column headers also update
            self.refresh()

    def _on_range(self, val: str):
        self._days = int(val.rstrip("d"))
        self._page = 0
        self.refresh()

    def _on_search(self, *_):
        if self._search_job:
            self.after_cancel(self._search_job)
        self._search_job = self.after(350, self._do_search)

    def _do_search(self):
        self._search_job = None
        self._page = 0
        self.refresh()

    def _prev_page(self):
        if self._page > 0:
            self._page -= 1
            self.refresh()

    def _next_page(self):
        total_pages = max(1, -(-self._total_rows // PAGE_SIZE))
        if self._page < total_pages - 1:
            self._page += 1
            self.refresh()