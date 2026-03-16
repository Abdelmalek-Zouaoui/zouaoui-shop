"""
views/sales_page.py
────────────────────────────────────────────────────────────────────────────
MVC Role : VIEW  (Full-page POS / New Sale)

Layout  (matches the pharmacy-style UI in the reference screenshot)
──────
  ┌─────────────────────────────────────────────────────────────────────┐
  │  ← │  🧾 New Sale  │  [══════ Barcode entry ══════]  │ + Add │ Clear│  ← TOP BAR
  ├─────────────────────────────────────────────────────────────────────┤
  │  #  │  Barcode  │  Name  │  Unit Price  │  Qty  │  Subtotal │ Remove│  ← COL HDR
  ├─────────────────────────────────────────────────────────────────────┤
  │                                                                     │
  │             (scrollable cart rows)                                  │  ← BODY
  │                                                                     │
  ├─────────────────────────────────────────────────────────────────────┤
  │  ITEMS: 0  │       TOTAL  0.00 DA DZD        │  [Checkout & Print]  │  ← FOOTER
  └─────────────────────────────────────────────────────────────────────┘

Public API
──────────
  add_to_cart(product_data)   — add dict {id, name, price, barcode, variation_id}
  remove_from_cart(index)     — remove by list position
  complete_sale()             — commit cart, clear, show toast
  load_products()             — refresh internal product list from DB
  focus_barcode()             — programmatically focus the barcode entry
  show_toast(msg, success)    — timed green/red notification
────────────────────────────────────────────────────────────────────────────
"""

import customtkinter as ctk

# ─── Design tokens ────────────────────────────────────────────────────────────
BG_PAGE        = "#0d1117"   # full page background
BG_TOPBAR      = "#0d1117"   # top bar
BG_COL_HDR     = "#161b26"   # column header strip
BG_BODY        = "#0d1117"   # scrollable area
BG_ROW_ODD     = "#131a27"
BG_ROW_EVEN    = "#0f1520"
BG_FOOTER      = "#0a0f1e"
BG_TOTAL_CARD  = "#101c2a"

ACCENT_CYAN    = "#06b6d4"   # barcode entry border & glow
ACCENT_CYAN_HV = "#0891b2"
ACCENT_GREEN   = "#22c55e"   # Checkout button
ACCENT_GREEN_HV= "#16a34a"
ACCENT_GREEN_DK= "#064e3b"   # footer background tint
BTN_ADD_BG     = "#1d4ed8"
BTN_ADD_HV     = "#1e40af"
BTN_CLEAR_BG   = "#7f1d1d"
BTN_CLEAR_HV   = "#991b1b"
BTN_BACK_BG    = "#1e293b"
BTN_BACK_HV    = "#334155"

DANGER         = "#ef4444"
DANGER_HV      = "#dc2626"

FG_PRIMARY     = "#e2e8f0"
FG_MUTED       = "#94a3b8"
FG_DIM         = "#475569"
FG_CYAN        = "#67e8f9"
FG_GREEN_BRIGHT= "#4ade80"
FG_GREEN_DIM   = "#6ee7b7"

BORDER_CYAN    = "#164e63"
BORDER_SUBTLE  = "#1e293b"
BORDER_COL_HDR = "#0891b2"

TOAST_OK_BG    = "#064e3b"
TOAST_OK_BDR   = "#0f9d72"
TOAST_OK_FG    = "#6ee7b7"
TOAST_ERR_BG   = "#7f1d1d"
TOAST_ERR_BDR  = "#c0392b"
TOAST_ERR_FG   = "#f87171"

FONT_MONO  = "Consolas"
FONT_UI    = "Segoe UI"

TOPBAR_H       = 80    # px
COL_HDR_H      = 44    # px
FOOTER_H       = 90    # px
ROW_H          = 52    # px
TOAST_DURATION = 3500  # ms

# Column widths (px) — must be set in constructors, never in .place()
W_NUM      = 48
W_BARCODE  = 160
W_PRICE    = 130
W_QTY      = 80
W_SUBTOTAL = 130
W_REMOVE   = 70


# ─── Font helpers ─────────────────────────────────────────────────────────────
def _mono(size: int, bold: bool = True) -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_MONO, size=size,
                       weight="bold" if bold else "normal")

def _ui(size: int, bold: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_UI, size=size,
                       weight="bold" if bold else "normal")

def _fmt(v: float) -> str:
    return f"{v:,.2f}"


# ══════════════════════════════════════════════════════════════════════════════
#  SalesPage
# ══════════════════════════════════════════════════════════════════════════════

class SalesPage(ctk.CTkFrame):
    """
    Full-page POS / New Sale view, styled after a pharmacy smart terminal.

    Parameters
    ----------
    parent      : parent CTk widget (content area in DashboardView)
    db_manager  : DatabaseManager — Model layer
    on_back     : optional Callable — fired when the ← button is pressed
                  (if None the button is hidden)
    """

    def __init__(self, parent, db_manager, on_back=None, **kw):
        super().__init__(parent, fg_color=BG_PAGE, corner_radius=0, **kw)
        self._db         = db_manager
        self._on_back    = on_back
        self.cart_items  = []   # list[dict]: id, name, barcode, price, qty, variation_id
        self._all_prods  = []   # full product list from DB
        self._toast_job  = None
        self._focus_job  = None

        # ── Master grid: 3 rows, 1 column ─────────────────────────────────
        self.grid_rowconfigure(0, weight=0)   # top bar
        self.grid_rowconfigure(1, weight=0)   # column headers
        self.grid_rowconfigure(2, weight=1)   # scrollable body
        self.grid_rowconfigure(3, weight=0)   # footer
        self.grid_columnconfigure(0, weight=1)

        self._build_topbar()
        self._build_col_headers()
        self._build_body()
        self._build_footer()
        self._build_toast()

        self.after(100, self.load_products)
        self.after(150, self.focus_barcode)

    # ══════════════════════════════════════════════════════════════════════
    # TOP BAR
    # ══════════════════════════════════════════════════════════════════════

    def _build_topbar(self):
        bar = ctk.CTkFrame(self, fg_color=BG_TOPBAR, corner_radius=0,
                           height=TOPBAR_H,
                           border_width=1, border_color=BORDER_CYAN)
        bar.grid(row=0, column=0, sticky="ew")
        bar.pack_propagate(False)

        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=12)
        inner.grid_columnconfigure(1, weight=1)   # barcode entry expands

        col = 0

        # ← Back button (optional)
        if self._on_back:
            ctk.CTkButton(
                inner, text="←", width=44, height=44,
                fg_color=BTN_BACK_BG, hover_color=BTN_BACK_HV,
                text_color=FG_MUTED, font=_ui(16, bold=True),
                corner_radius=8, command=self._on_back,
            ).grid(row=0, column=col, padx=(0, 10))
            col += 1

        # Title block
        title_frame = ctk.CTkFrame(inner, fg_color="transparent")
        title_frame.grid(row=0, column=col, padx=(0, 16))
        col += 1

        ctk.CTkLabel(title_frame, text="🧾  New Sale",
                     font=_mono(18, bold=True), text_color=FG_PRIMARY
                     ).pack(anchor="w")
        ctk.CTkLabel(title_frame, text="Scan or type a barcode to add items",
                     font=_ui(11), text_color=FG_DIM
                     ).pack(anchor="w")

        # Barcode entry (wide, cyan-glowing)
        self._bc_var = ctk.StringVar()
        self._bc_entry = ctk.CTkEntry(
            inner,
            textvariable=self._bc_var,
            placeholder_text="",
            fg_color="#0a1628",
            border_color=ACCENT_CYAN,
            border_width=2,
            text_color=FG_CYAN,
            placeholder_text_color=FG_DIM,
            font=_mono(16),
            height=48,
            corner_radius=8,
        )
        self._bc_entry.grid(row=0, column=col, sticky="ew", padx=(0, 12))
        self._bc_entry.bind("<Return>", self._on_barcode_enter)
        self._bc_entry.bind("<FocusOut>", self._schedule_barcode_refocus)
        col += 1

        # + Add button
        ctk.CTkButton(
            inner, text="＋  Add", width=110, height=48,
            fg_color=BTN_ADD_BG, hover_color=BTN_ADD_HV,
            text_color="#ffffff", font=_ui(13, bold=True),
            corner_radius=8,
            command=self._on_barcode_enter,
        ).grid(row=0, column=col, padx=(0, 8))
        col += 1

        # Clear button
        ctk.CTkButton(
            inner, text="🗑  Clear", width=110, height=48,
            fg_color=BTN_CLEAR_BG, hover_color=BTN_CLEAR_HV,
            text_color="#ffffff", font=_ui(13, bold=True),
            corner_radius=8,
            command=self._clear_cart,
        ).grid(row=0, column=col)

    # ══════════════════════════════════════════════════════════════════════
    # COLUMN HEADERS
    # ══════════════════════════════════════════════════════════════════════

    def _build_col_headers(self):
        hdr = ctk.CTkFrame(self, fg_color=BG_COL_HDR, corner_radius=0,
                           height=COL_HDR_H,
                           border_width=1, border_color=BORDER_COL_HDR)
        hdr.grid(row=1, column=0, sticky="ew")
        hdr.pack_propagate(False)

        row = ctk.CTkFrame(hdr, fg_color="transparent")
        row.pack(fill="both", expand=True, padx=12, pady=0)
        row.grid_columnconfigure(2, weight=1)   # Name column expands

        cols = [
            ("#",          W_NUM,      "center"),
            ("Barcode",    W_BARCODE,  "w"),
            ("Name",       0,          "w"),      # weight=1
            ("Unit Price", W_PRICE,    "e"),
            ("Qty",        W_QTY,      "center"),
            ("Subtotal",   W_SUBTOTAL, "e"),
            ("Remove",     W_REMOVE,   "center"),
        ]
        for c_idx, (label, width, anchor) in enumerate(cols):
            kw = {"width": width} if width else {}
            ctk.CTkLabel(
                row, text=label,
                font=_ui(11, bold=True), text_color=FG_CYAN,
                anchor=anchor, **kw,
            ).grid(row=0, column=c_idx,
                   sticky="nsew" if not width else "ns",
                   padx=(4 if c_idx == 0 else 8, 8),
                   pady=0)

    # ══════════════════════════════════════════════════════════════════════
    # SCROLLABLE BODY
    # ══════════════════════════════════════════════════════════════════════

    def _build_body(self):
        self._body_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=BG_BODY,
            scrollbar_button_color=BORDER_SUBTLE,
            scrollbar_button_hover_color=ACCENT_CYAN,
            corner_radius=0,
        )
        self._body_scroll.grid(row=2, column=0, sticky="nsew")
        self._body_scroll.grid_columnconfigure(2, weight=1)

        # Empty-cart placeholder
        self._empty_frame = ctk.CTkFrame(
            self._body_scroll, fg_color="transparent")
        self._empty_frame.grid(row=0, column=0, columnspan=7,
                               sticky="nsew", pady=80)
        self._empty_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self._empty_frame,
            text="🧾",
            font=ctk.CTkFont(size=44),
            text_color=FG_DIM,
        ).grid(row=0, column=0)
        ctk.CTkLabel(
            self._empty_frame,
            text="Your cart is empty.\nScan a barcode above to add items.",
            font=_ui(13), text_color=FG_DIM, justify="center",
        ).grid(row=1, column=0, pady=(6, 0))

    # ══════════════════════════════════════════════════════════════════════
    # FOOTER
    # ══════════════════════════════════════════════════════════════════════

    def _build_footer(self):
        footer = ctk.CTkFrame(
            self, fg_color=BG_FOOTER, corner_radius=0,
            height=FOOTER_H,
            border_width=1, border_color=ACCENT_GREEN,
        )
        footer.grid(row=3, column=0, sticky="ew")
        footer.pack_propagate(False)

        inner = ctk.CTkFrame(footer, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=20, pady=0)
        inner.grid_columnconfigure(1, weight=1)

        # — Items in cart (left) —
        items_block = ctk.CTkFrame(inner, fg_color="transparent")
        items_block.grid(row=0, column=0, sticky="ns", padx=(0, 30))

        ctk.CTkLabel(items_block, text="ITEMS IN CART",
                     font=_ui(10, bold=True), text_color=FG_MUTED
                     ).pack(anchor="w")
        self._items_count_var = ctk.StringVar(value="0")
        ctk.CTkLabel(items_block, textvariable=self._items_count_var,
                     font=_mono(26, bold=True), text_color=FG_PRIMARY
                     ).pack(anchor="w")

        # — Total card (centre) —
        total_card = ctk.CTkFrame(
            inner, fg_color=BG_TOTAL_CARD, corner_radius=10,
            border_width=1, border_color=ACCENT_GREEN,
        )
        total_card.grid(row=0, column=1, sticky="nsew",
                        padx=20, pady=10)

        ctk.CTkLabel(total_card, text="TOTAL",
                     font=_ui(10, bold=True), text_color=FG_MUTED
                     ).pack(side="left", padx=(20, 8))

        self._total_var = ctk.StringVar(value="0.00 DA  DZD")
        ctk.CTkLabel(total_card, textvariable=self._total_var,
                     font=_mono(24, bold=True), text_color=FG_GREEN_BRIGHT
                     ).pack(side="left", padx=(0, 20))

        # — Checkout button (right) —
        self._pay_btn = ctk.CTkButton(
            inner,
            text="🖨  Checkout & Print",
            width=220, height=58,
            fg_color=ACCENT_GREEN,
            hover_color=ACCENT_GREEN_HV,
            text_color="#ffffff",
            font=_ui(14, bold=True),
            corner_radius=10,
            command=self.complete_sale,
        )
        self._pay_btn.grid(row=0, column=2, sticky="ns", pady=14)
        self._pay_btn.configure(state="disabled",
                                fg_color="#1a4a2e")   # dim when empty

    # ══════════════════════════════════════════════════════════════════════
    # TOAST OVERLAY
    # ══════════════════════════════════════════════════════════════════════

    def _build_toast(self):
        self._toast = ctk.CTkFrame(
            self, fg_color=TOAST_OK_BG, corner_radius=12,
            border_width=1, border_color=TOAST_OK_BDR, width=360,
        )
        self._toast_icon = ctk.CTkLabel(
            self._toast, text="✔", font=ctk.CTkFont(size=22),
            text_color=TOAST_OK_FG, width=36)
        self._toast_icon.pack(side="left", padx=(14, 4), pady=14)
        self._toast_msg = ctk.CTkLabel(
            self._toast, text="", font=_ui(13),
            text_color=TOAST_OK_FG, anchor="w", wraplength=280)
        self._toast_msg.pack(side="left", fill="x", expand=True,
                             padx=(0, 14), pady=14)

    # ══════════════════════════════════════════════════════════════════════
    # PUBLIC API
    # ══════════════════════════════════════════════════════════════════════

    def focus_barcode(self):
        """Focus the barcode entry (called by DashboardView on tab switch)."""
        try:
            self._bc_entry.focus_set()
        except Exception:
            pass

    def load_products(self):
        """Fetch all products from the Model into _all_prods."""
        try:
            self._all_prods = self._db.get_all_products()
        except Exception:
            self._all_prods = []

    def add_to_cart(self, product_data: dict):
        """
        Add one unit of product_data to the cart.

        product_data keys: id, name, price, barcode (optional),
                           variation_id (None → resolved here)
        """
        if not product_data.get("variation_id"):
            vid = self._db.get_first_variation_id(product_data["id"])
            if vid is None:
                self.show_toast(
                    f"'{product_data['name']}' is out of stock.", success=False)
                return
            product_data = dict(product_data, variation_id=vid)

        # Check if same variation already in cart → increment qty
        for item in self.cart_items:
            if item["variation_id"] == product_data["variation_id"]:
                item["qty"] += 1
                self._refresh_cart()
                return

        product_data.setdefault("qty", 1)
        self.cart_items.append(product_data)
        self._refresh_cart()

    def remove_from_cart(self, index: int):
        """Remove cart item at *index* and refresh."""
        if 0 <= index < len(self.cart_items):
            self.cart_items.pop(index)
            self._refresh_cart()

    def complete_sale(self):
        """Commit every cart item to the DB, clear, show summary toast."""
        if not self.cart_items:
            self.show_toast("Cart is empty — scan a product first.",
                            success=False)
            return

        errors, sold = [], 0
        for item in self.cart_items:
            for _ in range(item.get("qty", 1)):
                ok, msg = self._db.sell_by_variation_id(
                    item["variation_id"], item["price"])
                if ok:
                    sold += 1
                else:
                    errors.append(f"• {item['name']}: {msg}")
                    break   # stop selling this item on first error

        total = sum(i["price"] * i.get("qty", 1) for i in self.cart_items)
        self.cart_items.clear()
        self._refresh_cart()

        if errors:
            self.show_toast(
                f"Partial sale: {sold} unit(s) sold.\n" + "\n".join(errors),
                success=False)
        else:
            self.show_toast(
                f"✔  Sale complete!  {sold} unit(s) — {_fmt(total)} DA",
                success=True)

        self.load_products()

    def show_toast(self, message: str, success: bool = True):
        """Show a timed coloured notification anchored to the bottom-right."""
        if self._toast_job:
            self.after_cancel(self._toast_job)
        bg  = TOAST_OK_BG  if success else TOAST_ERR_BG
        bdr = TOAST_OK_BDR if success else TOAST_ERR_BDR
        fg  = TOAST_OK_FG  if success else TOAST_ERR_FG
        self._toast.configure(fg_color=bg, border_color=bdr)
        self._toast_icon.configure(text="✔" if success else "✕",
                                   text_color=fg)
        self._toast_msg.configure(text=message, text_color=fg)
        self._toast.place(relx=1.0, rely=1.0, anchor="se", x=-20, y=-20)
        self._toast.lift()
        self._toast_job = self.after(TOAST_DURATION,
                                     lambda: self._toast.place_forget())

    # ══════════════════════════════════════════════════════════════════════
    # PRIVATE — cart refresh
    # ══════════════════════════════════════════════════════════════════════

    def _refresh_cart(self):
        """Destroy all cart rows and rebuild from self.cart_items."""
        for w in self._body_scroll.winfo_children():
            if w is not self._empty_frame:
                w.destroy()

        if not self.cart_items:
            self._empty_frame.grid()
            self._items_count_var.set("0")
            self._total_var.set("0.00 DA  DZD")
            self._pay_btn.configure(state="disabled", fg_color="#1a4a2e")
            return

        self._empty_frame.grid_remove()
        self._pay_btn.configure(state="normal", fg_color=ACCENT_GREEN)

        for idx, item in enumerate(self.cart_items):
            bg = BG_ROW_ODD if idx % 2 == 0 else BG_ROW_EVEN
            self._build_cart_row(idx, item, bg)

        # Footer totals
        total_units = sum(i.get("qty", 1) for i in self.cart_items)
        total_price = sum(i["price"] * i.get("qty", 1)
                          for i in self.cart_items)
        self._items_count_var.set(str(total_units))
        self._total_var.set(f"{_fmt(total_price)} DA  DZD")

    def _build_cart_row(self, idx: int, item: dict, bg: str):
        qty     = item.get("qty", 1)
        price   = item["price"]
        subtotal = price * qty

        row = ctk.CTkFrame(
            self._body_scroll,
            fg_color=bg,
            corner_radius=0,
            height=ROW_H,
            border_width=0,
        )
        row.grid(row=idx, column=0, columnspan=7,
                 sticky="ew", padx=0, pady=0)
        row.pack_propagate(False)
        row.grid_columnconfigure(2, weight=1)   # Name expands

        # Thin bottom separator
        ctk.CTkFrame(row, height=1, fg_color="#1a2540",
                     corner_radius=0).place(relx=0, rely=1.0,
                                            relwidth=1.0, anchor="sw")

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=8)
        inner.grid_columnconfigure(2, weight=1)

        # Col 0 — row number
        ctk.CTkLabel(inner, text=str(idx + 1),
                     font=_ui(12), text_color=FG_DIM,
                     width=W_NUM, anchor="center",
                     ).grid(row=0, column=0, sticky="ns", pady=0)

        # Col 1 — barcode
        ctk.CTkLabel(inner,
                     text=item.get("barcode") or "—",
                     font=_mono(11, bold=False), text_color=FG_MUTED,
                     width=W_BARCODE, anchor="w",
                     ).grid(row=0, column=1, sticky="ns", padx=(4, 8))

        # Col 2 — name (expands)
        ctk.CTkLabel(inner, text=item["name"],
                     font=_ui(13, bold=True), text_color=FG_PRIMARY,
                     anchor="w",
                     ).grid(row=0, column=2, sticky="nsew", padx=(0, 8))

        # Col 3 — unit price
        ctk.CTkLabel(inner, text=f"{_fmt(price)} DA",
                     font=_mono(12), text_color=FG_MUTED,
                     width=W_PRICE, anchor="e",
                     ).grid(row=0, column=3, sticky="ns", padx=(0, 8))

        # Col 4 — qty with − / + controls
        qty_frame = ctk.CTkFrame(inner, fg_color="transparent",
                                 width=W_QTY)
        qty_frame.grid(row=0, column=4, sticky="ns", padx=(0, 8))
        qty_frame.grid_propagate(False)
        qty_frame.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkButton(
            qty_frame, text="−", width=22, height=24,
            fg_color="#1e293b", hover_color="#334155",
            text_color=FG_PRIMARY, font=_ui(11, bold=True),
            corner_radius=4,
            command=lambda i=idx: self._decrement_qty(i),
        ).grid(row=0, column=0, padx=1, pady=14)

        ctk.CTkLabel(qty_frame, text=str(qty),
                     font=_mono(12), text_color=FG_PRIMARY,
                     anchor="center",
                     ).grid(row=0, column=1)

        ctk.CTkButton(
            qty_frame, text="＋", width=22, height=24,
            fg_color="#1e293b", hover_color="#334155",
            text_color=FG_PRIMARY, font=_ui(11, bold=True),
            corner_radius=4,
            command=lambda i=idx: self._increment_qty(i),
        ).grid(row=0, column=2, padx=1, pady=14)

        # Col 5 — subtotal
        ctk.CTkLabel(inner, text=f"{_fmt(subtotal)} DA",
                     font=_mono(12, bold=True), text_color=FG_GREEN_BRIGHT,
                     width=W_SUBTOTAL, anchor="e",
                     ).grid(row=0, column=5, sticky="ns", padx=(0, 8))

        # Col 6 — remove button
        ctk.CTkButton(
            inner, text="✕",
            width=32, height=32,
            fg_color=DANGER, hover_color=DANGER_HV,
            text_color="#ffffff",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=6,
            command=lambda i=idx: self.remove_from_cart(i),
        ).grid(row=0, column=6, sticky="ns",
               padx=(0, 4), pady=10)

    # ══════════════════════════════════════════════════════════════════════
    # PRIVATE — qty controls
    # ══════════════════════════════════════════════════════════════════════

    def _increment_qty(self, idx: int):
        if 0 <= idx < len(self.cart_items):
            self.cart_items[idx]["qty"] = \
                self.cart_items[idx].get("qty", 1) + 1
            self._refresh_cart()

    def _decrement_qty(self, idx: int):
        if 0 <= idx < len(self.cart_items):
            current = self.cart_items[idx].get("qty", 1)
            if current <= 1:
                self.remove_from_cart(idx)
            else:
                self.cart_items[idx]["qty"] = current - 1
                self._refresh_cart()

    def _clear_cart(self):
        """Clear all items without processing a sale."""
        self.cart_items.clear()
        self._refresh_cart()
        self.focus_barcode()

    # ══════════════════════════════════════════════════════════════════════
    # PRIVATE — barcode entry
    # ══════════════════════════════════════════════════════════════════════

    def _on_barcode_enter(self, _event=None):
        """Lookup barcode in loaded product list and add to cart."""
        raw = self._bc_var.get().strip()
        if not raw:
            return
        self._bc_var.set("")

        match = next(
            (p for p in self._all_prods if p[4] == raw),   # p[4] = barcode
            None
        )
        if match:
            pid, name, category, price, barcode, img_path, total_qty = match
            if total_qty <= 0:
                self.show_toast(f"'{name}' is out of stock.", success=False)
            else:
                self.add_to_cart({
                    "id": pid, "name": name, "price": price,
                    "barcode": barcode, "variation_id": None,
                })
        else:
            self.show_toast(f"Barcode '{raw}' not found.", success=False)

        self._bc_entry.focus_set()

    def _schedule_barcode_refocus(self, _event=None):
        if self._focus_job:
            self.after_cancel(self._focus_job)
        self._focus_job = self.after(100, self.focus_barcode)

    def refresh(self):
        """Called by DashboardView's ⟳ Refresh button."""
        self.load_products()