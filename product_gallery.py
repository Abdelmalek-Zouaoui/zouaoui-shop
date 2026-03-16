"""
product_gallery.py  (v5 – dashboard header integration)
─────────────────────────────────────────────────────────────────────────────
Changes from v4
───────────────
  Dashboard integration
    • ProductGallery now accepts an optional `dashboard` keyword argument.
      Pass a DashboardHeader instance and every mutating action (Sell, Edit
      save, Delete) will call dashboard.refresh() immediately after it calls
      gallery.refresh(), keeping the HUD stats in sync without any manual
      wiring in main.py.

    Usage:
        from dashboard_header import DashboardHeader
        from product_gallery   import ProductGallery

        hud     = DashboardHeader(root, conn=conn)
        gallery = ProductGallery(root, conn=conn, dashboard=hud)

    The `dashboard` argument is completely optional — omitting it leaves
    all existing behaviour identical to v4.
"""

import os
import sqlite3
from typing import Optional, Callable
from translations import tr

import customtkinter as ctk
from app_theme import th, ACCENT, ACCENT_HV
from tkinter import messagebox
from PIL import Image, ImageDraw


# ─────────────────────────────────────────────────────────────────────────────
# Design tokens
# ─────────────────────────────────────────────────────────────────────────────
CARD_WIDTH  = 200
IMG_SIZE    = (115, 115)
CURRENCY    = "DA"            # ← single place to change currency symbol

ACCENT        = "#3B82F6"
ACCENT_HOVER  = "#2563EB"
BG_PAGE       = "#0f172a"
BG_CARD       = "#1e1e2e"
BG_CARD_H     = "#252540"
BORDER_N      = "#334155"
BORDER_H      = "#3B82F6"
BORDER_OOS    = "#7F1D1D"     # red tint for fully-OOS cards

FG_TITLE      = "#E2E8F0"
FG_DIM        = "#64748B"
FG_VAR        = "#CBD5E1"
FG_GREEN      = "#22C55E"
FG_RED        = "#EF4444"
FG_PRICE      = "#34D399"
LOW_STOCK     = 5

# Button colours
BTN_EDIT_BG   = "#1D4ED8"
BTN_EDIT_HV   = "#2563EB"
BTN_DEL_BG    = "#7F1D1D"
BTN_DEL_HV    = "#EF4444"
BTN_SELL_BG   = "#16A34A"
BTN_SELL_HV   = "#22C55E"
BTN_SELL_DIS  = "#1f2d1f"     # greyed-out sell button when fully OOS
BTN_REST_BG   = "#0e4429"     # restock button
BTN_REST_HV   = "#16a34a"


# ─────────────────────────────────────────────────────────────────────────────
# Placeholder image
# ─────────────────────────────────────────────────────────────────────────────
def _make_placeholder(size=IMG_SIZE) -> Image.Image:
    img  = Image.new("RGBA", size, "#1e293b")
    draw = ImageDraw.Draw(img)
    w, h = size
    m    = 12
    draw.rounded_rectangle([m, m, w-m, h-m], radius=12,
                           outline="#334155", width=2)
    cx, cy = w//2, h//2
    draw.polygon([
        (cx-22,cy-18),(cx-38,cy-6),(cx-28,cy+4),(cx-20,cy-2),
        (cx-20,cy+30),(cx+20,cy+30),(cx+20,cy-2),(cx+28,cy+4),
        (cx+38,cy-6),(cx+22,cy-18),(cx+14,cy-28),(cx-14,cy-28),
    ], fill="#2d3f5e", outline="#3B82F6")
    return img


# ─────────────────────────────────────────────────────────────────────────────
# QuickSellPopup
# ─────────────────────────────────────────────────────────────────────────────
class QuickSellPopup(ctk.CTkToplevel):
    """
    Modal popup for recording a quick sale.

    Layout
    ──────
        ┌──────────────────────────────────────────┐
        │  🛒  Sell – <Product Name>  [dark header]  │
        ├──────────────────────────────────────────┤
        │  Select Variation   [combobox           ]│
        │  ─────────────────────────────────────── │
        │  Unit Price (DA)    [editable entry     ]│  ← pre-filled, overridable
        │  Quantity to Sell   [entry  default=1   ]│
        │  ─────────────────────────────────────── │
        │  Total Amount (DA)  XXXX.XX  (live label)│
        ├──────────────────────────────────────────┤
        │                    [Cancel] [Confirm Sale]│
        └──────────────────────────────────────────┘

    DB on confirm
    ─────────────
        UPDATE variations SET quantity = quantity - <qty>  WHERE id = <var_id>
        INSERT INTO sales (variation_id, quantity_sold, total_price)
               VALUES (<var_id>, <qty>, <entered_price> * <qty>)

    Note: the original product price in the `products` table is NEVER changed.
    """

    _W, _H = 440, 340

    def __init__(self, parent,
                 conn: sqlite3.Connection,
                 product: dict,
                 variations: list,
                 on_success: Callable):
        super().__init__(parent)

        self.conn       = conn
        self.product    = product
        self.on_success = on_success
        self.in_stock   = [v for v in variations if v.get("quantity", 0) > 0]

        self.title(f"Quick Sell  —  {product.get('name', '')}")
        self.geometry(f"{self._W}x{self._H}")
        self.resizable(False, False)
        self.configure(fg_color=th("BG_PAGE"))
        self.grab_set()
        self.lift()
        self.focus_force()

        self._build()

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build(self):
        # ── Title bar ────────────────────────────────────────────────────────
        title_bar = ctk.CTkFrame(self, fg_color=th("BG_HEADER"), corner_radius=0)
        title_bar.pack(fill="x")
        ctk.CTkLabel(
            title_bar,
            text=f"🛒  Sell  —  {self.product.get('name', '')}",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=th("FG_PRIMARY"), anchor="w"
        ).pack(anchor="w", padx=20, pady=12)

        # ── All-OOS early exit ───────────────────────────────────────────────
        if not self.in_stock:
            ctk.CTkLabel(
                self,
                text="⚠  All variations are OUT OF STOCK.\n"
                     "No sale can be recorded.",
                font=ctk.CTkFont(size=13), text_color=th("RED_FG"), justify="center"
            ).pack(expand=True)
            ctk.CTkButton(
                self, text="Close", command=self.destroy,
                fg_color="#334155", hover_color="#475569",
                width=100, height=36
            ).pack(pady=(0, 20))
            return

        # ── Variation label list ──────────────────────────────────────────────
        self._var_labels = [
            f"Size: {v['size']}  |  Color: {v['color']}  ({v['quantity']} left)"
            for v in self.in_stock
        ]

        # ── Body grid ────────────────────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="x", padx=28, pady=(16, 0))
        body.grid_columnconfigure(1, weight=1)

        r = 0

        # Variation combobox
        ctk.CTkLabel(body, text=tr("Select Variation"),
                     font=ctk.CTkFont(size=12), text_color=th("FG_MUTED"), anchor="w"
                     ).grid(row=r, column=0, sticky="w", pady=(0, 2))
        self._combo = ctk.CTkComboBox(
            body, values=self._var_labels,
            width=260, height=34,
            border_color="#334155", fg_color="#1e293b",
            text_color=th("FG_PRIMARY"), button_color=ACCENT,
            button_hover_color=ACCENT_HOVER,
            dropdown_fg_color="#1e293b",
            font=ctk.CTkFont(size=12),
            state="readonly",
            command=self._on_variation_changed)
        self._combo.set(self._var_labels[0])
        self._combo.grid(row=r, column=1, sticky="w", padx=(12, 0))

        r += 1
        # Thin divider
        ctk.CTkFrame(body, height=1, fg_color="#334155"
                     ).grid(row=r, column=0, columnspan=2,
                            sticky="ew", pady=8)

        r += 1
        # Unit Price entry (editable, pre-filled from DB)
        ctk.CTkLabel(body, text=f"Unit Price ({CURRENCY})",
                     font=ctk.CTkFont(size=12), text_color=th("FG_MUTED"), anchor="w"
                     ).grid(row=r, column=0, sticky="w", pady=4)

        self._price_var = ctk.StringVar(
            value=f"{float(self.product.get('price') or 0):.2f}")
        self._price_var.trace_add("write", lambda *_: self._update_total())
        self._price_entry = ctk.CTkEntry(
            body, textvariable=self._price_var,
            width=120, height=34,
            border_color=ACCENT, fg_color="#1e293b",
            text_color=FG_PRICE, font=ctk.CTkFont(size=13, weight="bold"))
        self._price_entry.grid(row=r, column=1, sticky="w", padx=(12, 0))

        r += 1
        # Quantity entry
        ctk.CTkLabel(body, text=tr("Quantity to Sell"),
                     font=ctk.CTkFont(size=12), text_color=th("FG_MUTED"), anchor="w"
                     ).grid(row=r, column=0, sticky="w", pady=4)
        self._qty_var = ctk.StringVar(value="1")
        self._qty_var.trace_add("write", lambda *_: self._update_total())
        ctk.CTkEntry(
            body, textvariable=self._qty_var,
            width=90, height=34,
            border_color="#334155", fg_color="#1e293b",
            text_color=th("FG_PRIMARY"), font=ctk.CTkFont(size=13)
        ).grid(row=r, column=1, sticky="w", padx=(12, 0))

        r += 1
        # Thin divider
        ctk.CTkFrame(body, height=1, fg_color="#334155"
                     ).grid(row=r, column=0, columnspan=2,
                            sticky="ew", pady=8)

        r += 1
        # Live total (label, not editable)
        ctk.CTkLabel(body, text=f"Total Amount ({CURRENCY})",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=th("FG_MUTED"), anchor="w"
                     ).grid(row=r, column=0, sticky="w", pady=4)
        self._lbl_total = ctk.CTkLabel(
            body, text="—",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=th("GREEN_FG"), anchor="w")
        self._lbl_total.grid(row=r, column=1, sticky="w", padx=(12, 0))

        # Trigger first total calculation
        self._update_total()

        # ── Bottom buttons ────────────────────────────────────────────────────
        ctk.CTkFrame(self, height=1, fg_color="#334155"
                     ).pack(fill="x", pady=(12, 0))
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=28, pady=(10, 16))

        ctk.CTkButton(
            btn_row, text=tr("Cancel"), command=self.destroy,
            fg_color="#334155", hover_color="#475569",
            width=100, height=36, corner_radius=8
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row, text=tr("Confirm Sale"), command=self._confirm,
            fg_color=BTN_SELL_BG, hover_color=BTN_SELL_HV,
            font=ctk.CTkFont(size=13, weight="bold"),
            width=145, height=36, corner_radius=8
        ).pack(side="right")

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _selected_var(self) -> dict:
        idx = self._var_labels.index(self._combo.get())
        return self.in_stock[idx]

    def _on_variation_changed(self, _=None):
        """Keep price pre-fill in sync when variation changes (optional)."""
        self._update_total()

    def _update_total(self):
        """Recompute total from the price AND qty entries live."""
        try:
            price = float(self._price_var.get())
            qty   = int(self._qty_var.get())
            if price < 0 or qty <= 0:
                raise ValueError
            text = f"{price * qty:.2f} {CURRENCY}"
        except (ValueError, AttributeError):
            text = "—"
        if hasattr(self, "_lbl_total"):
            self._lbl_total.configure(text=text)

    # ── Confirm ───────────────────────────────────────────────────────────────
    def _confirm(self):
        # Validate price
        try:
            unit_price = float(self._price_var.get())
            if unit_price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Price",
                f"Please enter a valid positive price in {CURRENCY}.",
                parent=self)
            return

        # Validate quantity
        qty_str = self._qty_var.get().strip()
        if not qty_str.isdigit() or int(qty_str) <= 0:
            messagebox.showerror(
                "Invalid Quantity",
                "Please enter a whole number greater than 0.",
                parent=self)
            return

        qty = int(qty_str)
        var = self._selected_var()

        # Check stock
        if qty > var["quantity"]:
            messagebox.showwarning(
                "Insufficient Stock",
                f"You requested {qty} unit(s) but only "
                f"{var['quantity']} are available for:\n\n"
                f"  Size: {var['size']}  |  Color: {var['color']}",
                parent=self)
            return

        total = unit_price * qty

        # DB write
        try:
            cur = self.conn.cursor()
            cur.execute(
                "UPDATE variations SET quantity = quantity - ? WHERE id = ?",
                (qty, var["id"]))
            cur.execute(
                "INSERT INTO sales (variation_id, quantity_sold, total_price) "
                "VALUES (?, ?, ?)",
                (var["id"], qty, total))
            self.conn.commit()
        except sqlite3.Error as e:
            self.conn.rollback()
            messagebox.showerror("Database Error", str(e), parent=self)
            return

        messagebox.showinfo(
            "Sale Recorded ✔",
            f"Sold {qty}×  Size {var['size']} / {var['color']}\n"
            f"Unit price : {unit_price:.2f} {CURRENCY}\n"
            f"Total      : {total:.2f} {CURRENCY}",
            parent=self)

        if callable(self.on_success):
            self.on_success()
        self.destroy()


# ─────────────────────────────────────────────────────────────────────────────
# Product Card
# ─────────────────────────────────────────────────────────────────────────────
class _ProductCard(ctk.CTkFrame):
    """
    Card widget for one product.

    The "Sell" button is visually disabled (greyed) when every single
    variation of this product has quantity == 0.
    """

    def __init__(self, parent, product: dict, variations: list,
                 conn: sqlite3.Connection, on_refresh: Callable, **kw):
        # Detect whether the product is fully OOS
        self._fully_oos = all(v.get("quantity", 0) == 0 for v in variations) \
                          if variations else True

        super().__init__(
            parent, width=CARD_WIDTH,
            fg_color=th("BG_CARD"), corner_radius=14,
            border_width=1,
            border_color=BORDER_OOS if self._fully_oos else th("BORDER"),
            **kw)

        self.product    = product
        self.variations = variations
        self.conn       = conn
        self.on_refresh = on_refresh
        self._img_ref   = None

        self._build()
        self._bind_hover()

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build(self):
        self.grid_propagate(False)

        # ── Action bar: Edit (blue) + Delete (red) ────────────────────────────
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(8, 0))

        ctk.CTkButton(
            bar, text="✏  Edit", width=72, height=28,
            fg_color=BTN_EDIT_BG, hover_color=BTN_EDIT_HV,
            font=ctk.CTkFont(size=11, weight="bold"), corner_radius=6,
            command=self._on_edit
        ).pack(side="right", padx=(4, 0))

        ctk.CTkButton(
            bar, text="📦", width=34, height=28,
            fg_color=BTN_REST_BG, hover_color=BTN_REST_HV,
            font=ctk.CTkFont(size=13), corner_radius=6,
            command=self._on_restock
        ).pack(side="right", padx=(4, 0))

        ctk.CTkButton(
            bar, text="🗑", width=34, height=28,
            fg_color=BTN_DEL_BG, hover_color=BTN_DEL_HV,
            font=ctk.CTkFont(size=13), corner_radius=6,
            command=self._on_delete
        ).pack(side="right")

        # ── Product image ─────────────────────────────────────────────────────
        img_pil = self._load_image(self.product.get("image_path"))
        ctk_img = ctk.CTkImage(light_image=img_pil, dark_image=img_pil,
                               size=IMG_SIZE)
        self._img_ref = ctk_img
        ctk.CTkLabel(self, image=ctk_img, text="",
                     width=IMG_SIZE[0], height=IMG_SIZE[1],
                     corner_radius=10, fg_color="#0f172a"
                     ).pack(padx=14, pady=(4, 8))

        # ── Category badge ────────────────────────────────────────────────────
        badge = ctk.CTkFrame(self, fg_color="#1e3a5f", corner_radius=6)
        badge.pack(anchor="w", padx=14)
        ctk.CTkLabel(badge, text=self.product.get("category", ""),
                     font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=ACCENT, padx=6, pady=2).pack()

        # ── Product name ──────────────────────────────────────────────────────
        ctk.CTkLabel(
            self, text=self.product.get("name", "Unnamed"),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=th("FG_PRIMARY"),
            wraplength=CARD_WIDTH - 28, justify="left"
        ).pack(anchor="w", padx=14, pady=(6, 2))

        # ── Price ─────────────────────────────────────────────────────────────
        price = float(self.product.get("price") or 0.0)
        ctk.CTkLabel(
            self, text=f"{price:.2f} {CURRENCY}",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=FG_PRICE
        ).pack(anchor="w", padx=14, pady=(0, 4))

        # ── Barcode (click to copy) ───────────────────────────────────────────
        bc = self.product.get("barcode") or ""
        if bc:
            bc_lbl = ctk.CTkLabel(
                self, text=f"🔖 {bc}",
                font=ctk.CTkFont(size=10),
                text_color="#475569", cursor="hand2",
                anchor="w")
            bc_lbl.pack(anchor="w", padx=14, pady=(0, 4))
            bc_lbl.bind("<Button-1>", lambda _e, v=bc: self._copy_barcode(v, bc_lbl))

        # ── Divider ───────────────────────────────────────────────────────────
        ctk.CTkFrame(self, height=1, fg_color="#334155"
                     ).pack(fill="x", padx=14, pady=(4, 6))

        # ── Variations table ──────────────────────────────────────────────────
        self._build_variations()

        # ── Sell button ───────────────────────────────────────────────────────
        ctk.CTkFrame(self, height=1, fg_color="#334155"
                     ).pack(fill="x", padx=14, pady=(6, 6))

        if self._fully_oos:
            # Disabled appearance + tooltip-like label
            ctk.CTkButton(
                self, text=tr("Out of Stock btn"),
                fg_color=BTN_SELL_DIS, hover_color=BTN_SELL_DIS,
                text_color="#4B5563",
                font=ctk.CTkFont(size=13, weight="bold"),
                height=34, corner_radius=8, state="disabled"
            ).pack(fill="x", padx=14, pady=(0, 6))
            ctk.CTkLabel(
                self, text=tr("All variations are sold out"),
                font=ctk.CTkFont(size=10), text_color=th("RED_FG")
            ).pack(pady=(0, 8))
        else:
            ctk.CTkButton(
                self, text=tr("Sell"),
                fg_color=BTN_SELL_BG, hover_color=BTN_SELL_HV,
                font=ctk.CTkFont(size=13, weight="bold"),
                height=34, corner_radius=8,
                command=self._on_sell
            ).pack(fill="x", padx=14, pady=(0, 12))

    def _build_variations(self):
        if not self.variations:
            ctk.CTkLabel(self, text=tr("No variations"),
                         font=ctk.CTkFont(size=11),
                         text_color=th("FG_MUTED")
                         ).pack(anchor="w", padx=14, pady=(0, 4))
            return

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(0, 2))
        for col, (txt, w) in enumerate(
                [("Size", 48), ("Color", 68), ("Qty", 65)]):
            ctk.CTkLabel(hdr, text=txt, width=w,
                         font=ctk.CTkFont(size=10, weight="bold"),
                         text_color=th("FG_MUTED"), anchor="w"
                         ).grid(row=0, column=col, padx=(0, 4))

        for var in self.variations:
            qty = var.get("quantity", 0)
            row = ctk.CTkFrame(self, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=1)

            ctk.CTkLabel(row, text=str(var.get("size", "")), width=48,
                         font=ctk.CTkFont(size=11), text_color=th("FG_MUTED"),
                         anchor="w"
                         ).grid(row=0, column=0, padx=(0, 4))
            ctk.CTkLabel(row, text=str(var.get("color", "")), width=68,
                         font=ctk.CTkFont(size=11), text_color=th("FG_MUTED"),
                         anchor="w"
                         ).grid(row=0, column=1, padx=(0, 4))

            if qty == 0:
                ctk.CTkLabel(row, text=tr("OUT OF STOCK"), width=80,
                             font=ctk.CTkFont(size=9, weight="bold"),
                             text_color=th("RED_FG"), anchor="w"
                             ).grid(row=0, column=2)
            else:
                dot_color = th("RED_FG") if qty <= LOW_STOCK else th("GREEN_FG")
                qf = ctk.CTkFrame(row, fg_color="transparent")
                qf.grid(row=0, column=2)
                ctk.CTkLabel(qf, text="●", font=ctk.CTkFont(size=8),
                             text_color=dot_color).pack(side="left")
                ctk.CTkLabel(qf, text=f" {qty}",
                             font=ctk.CTkFont(size=11, weight="bold"),
                             text_color=dot_color).pack(side="left")

    # ── Copy barcode to clipboard ────────────────────────────────────────────
    def _copy_barcode(self, value: str, label):
        """Copy barcode to clipboard and flash the label green as feedback."""
        try:
            self.clipboard_clear()
            self.clipboard_append(value)
            # Visual feedback: flash green then restore
            label.configure(text=f"✔ Copied!", text_color="#34d399")
            self.after(1200, lambda: label.configure(
                text=f"🔖 {value}", text_color="#475569"))
        except Exception:
            pass

    # ── Image loader ──────────────────────────────────────────────────────────
    @staticmethod
    def _load_image(path: Optional[str]) -> Image.Image:
        if path and os.path.isfile(path):
            try:
                img = Image.open(path).convert("RGBA")
                img.thumbnail(IMG_SIZE, Image.LANCZOS)
                canvas = Image.new("RGBA", IMG_SIZE, (15, 23, 42, 255))
                off = ((IMG_SIZE[0]-img.width)//2,
                       (IMG_SIZE[1]-img.height)//2)
                canvas.paste(img, off, img)
                return canvas
            except Exception:
                pass
        return _make_placeholder()

    # ── Actions ───────────────────────────────────────────────────────────────
    def _on_edit(self):
        from views.add_product_window import AddProductWindow
        # Walk up to the ProductGallery to get db_manager
        db = None
        w = self.master
        while w is not None:
            if isinstance(w, ProductGallery):
                db = w._db
                break
            w = getattr(w, "master", None)
        AddProductWindow(
            self.winfo_toplevel(),
            db_manager=db,
            product_data={**self.product, "variations": self.variations},
            on_save_callback=self.on_refresh)

    def _on_delete(self):
        name = self.product.get("name", "this product")
        if not messagebox.askyesno(
                "Confirm Delete",
                f"Delete '{name}' and all its variations?\n"
                "This cannot be undone.",
                icon="warning"):
            return
        try:
            cur = self.conn.cursor()
            pid = self.product["id"]
            cur.execute("DELETE FROM variations WHERE product_id=?", (pid,))
            cur.execute("DELETE FROM products   WHERE id=?",         (pid,))
            self.conn.commit()
        except sqlite3.Error as e:
            self.conn.rollback()
            messagebox.showerror("Delete Failed", str(e))
            return
        self.on_refresh()

    def _on_sell(self):
        QuickSellPopup(
            self.winfo_toplevel(),
            conn=self.conn,
            product=self.product,
            variations=self.variations,
            on_success=self.on_refresh)

    def _on_restock(self):
        # Walk up to ProductGallery to get db_manager
        db = None
        w = self.master
        while w is not None:
            if isinstance(w, ProductGallery):
                db = w._db
                break
            w = getattr(w, "master", None)
        RestockPopup(
            self.winfo_toplevel(),
            db_manager=db,
            product=self.product,
            variations=self.variations,
            on_success=self.on_refresh)

    # ── Hover highlight ───────────────────────────────────────────────────────
    def _bind_hover(self):
        # OOS cards keep their red border; normal cards go blue on hover
        normal_border = BORDER_OOS if self._fully_oos else BORDER_N

        def enter(_):
            self.configure(border_color=BORDER_H, fg_color=th("BG_CARD"))
        def leave(_):
            self.configure(border_color=normal_border, fg_color=th("BG_CARD"))

        for w in [self] + list(self.winfo_children()):
            w.bind("<Enter>", enter)
            w.bind("<Leave>", leave)


# ─────────────────────────────────────────────────────────────────────────────
# Gallery
# ─────────────────────────────────────────────────────────────────────────────
class ProductGallery(ctk.CTkScrollableFrame):
    """Scrollable product-card grid backed by SQLite3.

    Parameters
    ----------
    parent   : CTk widget
    conn     : sqlite3.Connection
    columns  : int  — initial column count (default 3)
    dashboard: DashboardHeader | None
               Optional reference to a DashboardHeader instance.
               When provided, dashboard.refresh() is called automatically
               after every Sell, Edit-save, or Delete action so the HUD
               stats stay in sync.
    """

    PAGE_SIZE = 20   # products shown per page

    def __init__(self, parent, conn: sqlite3.Connection = None,
                 columns: int = 3,
                 dashboard=None,   # type: DashboardHeader | None
                 db_manager=None,  # accepted from dashboard.py page factory
                 role: str = None, # accepted from dashboard.py page factory
                 **kw):
        # db_manager / role are consumed here and must NOT be forwarded to
        # CTkScrollableFrame (it doesn't know about them → TypeError).
        if db_manager is not None and conn is None:
            conn = db_manager.conn
        self._db = db_manager

        super().__init__(parent, fg_color=th("BG_PAGE"),
                         scrollbar_button_color=th("BORDER"),
                         scrollbar_button_hover_color=ACCENT, **kw)
        self.conn      = conn
        self.columns   = columns
        self.dashboard = dashboard
        self._cards    = []

        # ── Pagination state ──────────────────────────────────────────────
        self._page       = 0    # current 0-based page
        self._total      = 0    # total matching products
        self._search_job = None # debounce timer id

        for c in range(self.columns):
            self.grid_columnconfigure(c, weight=1)

        self._build_toolbar()
        self.refresh()

    # ── Toolbar ───────────────────────────────────────────────────────────────
    def _build_toolbar(self):
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, columnspan=self.columns,
                 sticky="ew", padx=4, pady=(8, 16))
        bar.grid_columnconfigure(0, weight=1)

        # Row 0 — search + buttons
        self._search_var = ctk.StringVar()
        # Debounce: wait 350 ms after last keystroke before refreshing
        self._search_var.trace_add("write", self._on_search_changed)
        ctk.CTkEntry(
            bar, textvariable=self._search_var,
            placeholder_text=tr("Search products"),
            height=38, border_color="#334155", fg_color="#1e293b",
            text_color=th("FG_PRIMARY"), font=ctk.CTkFont(size=13)
        ).grid(row=0, column=0, sticky="ew", padx=(0, 10))

        ctk.CTkButton(
            bar, text=tr("Refresh"), command=self.refresh,
            width=110, height=38, fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            font=ctk.CTkFont(size=13, weight="bold"), corner_radius=8
        ).grid(row=0, column=1)

        ctk.CTkSegmentedButton(
            bar, values=["2 cols", "3 cols", "4 cols"],
            command=self._on_cols,
            font=ctk.CTkFont(size=12),
            selected_color=ACCENT, selected_hover_color=ACCENT_HOVER,
            height=38
        ).grid(row=0, column=2, padx=(10, 0))

        # Row 1 — status label (left) + pagination controls (right)
        row1 = ctk.CTkFrame(bar, fg_color="transparent")
        row1.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        row1.grid_columnconfigure(0, weight=1)

        self._status = ctk.CTkLabel(
            row1, text="",
            font=ctk.CTkFont(size=11), text_color=th("FG_MUTED"), anchor="w")
        self._status.grid(row=0, column=0, sticky="w")

        # Pagination bar
        pag = ctk.CTkFrame(row1, fg_color="transparent")
        pag.grid(row=0, column=1, sticky="e")

        self._btn_prev = ctk.CTkButton(
            pag, text=tr("Prev"), width=90, height=30,
            fg_color="#1e293b", hover_color="#334155",
            font=ctk.CTkFont(size=12), corner_radius=6,
            command=self._prev_page)
        self._btn_prev.pack(side="left", padx=(0, 6))

        self._lbl_page = ctk.CTkLabel(
            pag, text="Page 1 / 1",
            font=ctk.CTkFont(size=12), text_color=th("FG_MUTED"), width=90,
            anchor="center")
        self._lbl_page.pack(side="left", padx=2)

        self._btn_next = ctk.CTkButton(
            pag, text=tr("Next"), width=90, height=30,
            fg_color="#1e293b", hover_color="#334155",
            font=ctk.CTkFont(size=12), corner_radius=6,
            command=self._next_page)
        self._btn_next.pack(side="left", padx=(6, 0))

    def _on_cols(self, v: str):
        self.columns = int(v.split()[0])
        for c in range(4):
            self.grid_columnconfigure(
                c, weight=1 if c < self.columns else 0)
        self.refresh()

    def _on_search_changed(self, *_):
        """Debounce search: reset to page 0 and wait 350 ms."""
        if self._search_job is not None:
            self.after_cancel(self._search_job)
        self._search_job = self.after(350, self._search_committed)

    def _search_committed(self):
        self._search_job = None
        self._page = 0
        self.refresh()

    def _prev_page(self):
        if self._page > 0:
            self._page -= 1
            self.refresh()

    def _next_page(self):
        total_pages = max(1, -(-self._total // self.PAGE_SIZE))  # ceiling div
        if self._page < total_pages - 1:
            self._page += 1
            self.refresh()

    # ── Data layer ────────────────────────────────────────────────────────────
    def _fetch_page(self, search: str = "") -> list:
        """
        Returns one page of product dicts using the DatabaseManager
        if available, otherwise falls back to a direct SQL query on self.conn.
        """
        if self._db is not None:
            # Fast path — uses the optimised paginated method in DatabaseManager
            return self._db.get_products_page(
                page=self._page,
                page_size=self.PAGE_SIZE,
                search=search)
        # Fallback: direct connection (standalone / demo mode)
        try:
            like   = f"%{search}%"
            offset = self._page * self.PAGE_SIZE
            rows = self.conn.execute("""
                SELECT p.id, p.name, p.category, p.image_path, p.price, p.barcode,
                       v.id, v.size, v.color, v.quantity
                FROM   products p
                LEFT JOIN variations v ON v.product_id = p.id
                WHERE  p.name LIKE ? OR p.category LIKE ?
                ORDER BY p.category, p.name
                LIMIT ? OFFSET ?
            """, (like, like, self.PAGE_SIZE, offset)).fetchall()
        except sqlite3.Error as e:
            messagebox.showerror("DB Error", f"Could not load products:\n{e}")
            return []

        products: dict = {}
        for r in rows:
            pid = r[0]
            if pid not in products:
                products[pid] = {
                    "id": pid, "name": r[1], "category": r[2],
                    "image_path": r[3], "price": r[4], "barcode": r[5],
                    "variations": []}
            if r[6] is not None:
                products[pid]["variations"].append(
                    {"id": r[6], "size": r[7],
                     "color": r[8], "quantity": r[9]})
        return list(products.values())

    def _count_total(self, search: str = "") -> int:
        """Returns total matching product count for pagination maths."""
        if self._db is not None:
            return self._db.count_products(search)
        try:
            like = f"%{search}%"
            row  = self.conn.execute("""
                SELECT COUNT(DISTINCT p.id) FROM products p
                WHERE p.name LIKE ? OR p.category LIKE ?
            """, (like, like)).fetchone()
            return row[0] if row else 0
        except sqlite3.Error:
            return 0

    # ── Public API ────────────────────────────────────────────────────────────
    def refresh(self):
        """
        Load the current page from the DB and rebuild the card grid.
        Only PAGE_SIZE products are fetched and rendered at a time.
        """
        # Destroy old cards
        for c in self._cards:
            c.destroy()
        self._cards.clear()

        search = self._search_var.get() if hasattr(self, "_search_var") else ""

        # Count total for pagination controls
        self._total  = self._count_total(search)
        total_pages  = max(1, -(-self._total // self.PAGE_SIZE))  # ceiling div
        # Clamp page in case total shrank (e.g. after deleting last item on page)
        self._page   = min(self._page, total_pages - 1)

        products = self._fetch_page(search)

        if not products:
            self._empty_state()
            if hasattr(self, "_status"):
                self._status.configure(
                    text="No products found." if self._total == 0
                    else "No products on this page.")
        else:
            for idx, p in enumerate(products):
                card = _ProductCard(
                    self, product=p, variations=p["variations"],
                    conn=self.conn, on_refresh=self._on_card_action)
                card.grid(
                    row=(idx // self.columns) + 1,
                    column=idx % self.columns,
                    padx=10, pady=10, sticky="n")
                self._cards.append(card)

            start = self._page * self.PAGE_SIZE + 1
            end   = start + len(products) - 1
            self._status.configure(
                text=f"Showing {start}–{end} of {self._total} product(s)")

        # Update pagination controls
        if hasattr(self, "_lbl_page"):
            self._lbl_page.configure(
                text=f"Page {self._page + 1} / {total_pages}")
            self._btn_prev.configure(
                state="normal" if self._page > 0 else "disabled",
                fg_color=ACCENT if self._page > 0 else "#1e293b")
            self._btn_next.configure(
                state="normal" if self._page < total_pages - 1 else "disabled",
                fg_color=ACCENT if self._page < total_pages - 1 else "#1e293b")

        # Keep the dashboard header in sync
        if self.dashboard is not None:
            try:
                self.dashboard.refresh()
            except Exception:
                pass

    def _on_card_action(self):
        """Called by every card action (Sell / Edit / Delete).
        Refreshes both the gallery grid and the dashboard header."""
        self.refresh()

    # ── Empty state ───────────────────────────────────────────────────────────
    def _empty_state(self):
        f = ctk.CTkFrame(self, fg_color="transparent")
        f.grid(row=1, column=0, columnspan=self.columns, padx=40, pady=60)
        self._cards.append(f)
        ctk.CTkLabel(f, text="👕", font=ctk.CTkFont(size=52)).pack()
        ctk.CTkLabel(f, text=tr("No products yet"),
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=th("FG_PRIMARY")).pack(pady=(8, 4))
        ctk.CTkLabel(f, text=tr("Add first product"),
                     font=ctk.CTkFont(size=13), text_color=th("FG_MUTED")).pack()


# ─────────────────────────────────────────────────────────────────────────────
# Restock Popup
# ─────────────────────────────────────────────────────────────────────────────
class RestockPopup(ctk.CTkToplevel):
    """
    Modal popup to add stock to one or more variations of a product.

    Layout
    ──────
      Title bar  —  "📦 Restock – <Product Name>"
      For each variation:
        Size · Color · current qty  →  [+  entry  ] add button
      [Confirm Restock] button at bottom
    """

    _W, _H = 460, 80   # base height — grows with variations

    def __init__(self, parent, db_manager, product: dict,
                 variations: list, on_success=None):
        super().__init__(parent)
        self._db         = db_manager
        self.product     = product
        self.variations  = variations
        self.on_success  = on_success
        self._qty_vars   = []   # list of (var_id, StringVar)

        name = product.get("name", "Product")
        self.title(f"Restock — {name}")
        # Enough room for header + rows + button bar; always at least 360px
        h = max(360, 160 + len(variations) * 62 + 100)
        self.geometry(f"480x{h}")
        self.resizable(False, True)
        self.configure(fg_color=th("BG_PAGE"))
        self.grab_set()
        self.lift()
        self.focus_force()

        self._build()
        # Enter key confirms from anywhere in the popup
        self.bind("<Return>", lambda _e: self._confirm())

    def _build(self):
        # Title bar
        tb = ctk.CTkFrame(self, fg_color="#1e1e2e", corner_radius=0)
        tb.pack(fill="x")
        ctk.CTkLabel(
            tb,
            text=f"📦  Restock  —  {self.product.get('name', '')}",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color="#E2E8F0", anchor="w"
        ).pack(anchor="w", padx=20, pady=12)

        # Column headers
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=20, pady=(10, 2))
        for col, (txt, w) in enumerate(
                [("Size", 90), ("Color", 110), ("Current", 75), ("Add Qty", 100)]):
            ctk.CTkLabel(hdr, text=txt, width=w,
                         font=ctk.CTkFont(family="Segoe UI",
                                          size=10, weight="bold"),
                         text_color="#64748B", anchor="w"
                         ).grid(row=0, column=col, padx=(0, 8))

        # One row per variation
        if not self.variations:
            ctk.CTkLabel(self,
                         text=tr("No variations found"),
                         font=ctk.CTkFont(size=12),
                         text_color="#94a3b8"
                         ).pack(pady=20)
        else:
            body = ctk.CTkScrollableFrame(
                self, fg_color="transparent",
                scrollbar_button_color="#334155",
                height=min(len(self.variations) * 62, 280))
            body.pack(fill="x", expand=False, padx=20, pady=(0, 4))

            for var in self.variations:
                qty_var = ctk.StringVar(value="")
                self._qty_vars.append((var["id"], qty_var))

                row = ctk.CTkFrame(body, fg_color=th("BG_ROW"), corner_radius=6)
                row.pack(fill="x", pady=3)

                # Size
                ctk.CTkLabel(row, text=str(var.get("size", "—")),
                             width=90, font=ctk.CTkFont(size=12),
                             text_color="#E2E8F0", anchor="w"
                             ).grid(row=0, column=0,
                                    padx=(10, 8), pady=10, sticky="w")
                # Color
                ctk.CTkLabel(row, text=str(var.get("color", "—")),
                             width=110, font=ctk.CTkFont(size=12),
                             text_color="#E2E8F0", anchor="w"
                             ).grid(row=0, column=1, padx=(0, 8),
                                    pady=10, sticky="w")
                # Current qty with colour coding
                qty = var.get("quantity", 0)
                qty_color = "#EF4444" if qty == 0                     else ("#F59E0B" if qty <= 5 else "#22C55E")
                ctk.CTkLabel(row, text=str(qty), width=75,
                             font=ctk.CTkFont(size=13, weight="bold"),
                             text_color=qty_color, anchor="w"
                             ).grid(row=0, column=2, padx=(0, 8),
                                    pady=10, sticky="w")
                # Add qty entry
                ctk.CTkEntry(
                    row, textvariable=qty_var,
                    width=90, height=30,
                    placeholder_text="e.g. 10",
                    fg_color=th("BG_ENTRY"), border_color=th("BORDER_INPUT"),
                    border_width=1, text_color="#E2E8F0",
                    font=ctk.CTkFont(size=12),
                    placeholder_text_color="#475569",
                ).grid(row=0, column=3, padx=(0, 10), pady=10)

        # Divider + Confirm button
        ctk.CTkFrame(self, height=1, fg_color="#334155"
                     ).pack(fill="x", pady=(4, 0))
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=12)

        ctk.CTkButton(
            btn_row, text=tr("Cancel"), command=self.destroy,
            fg_color="#334155", hover_color="#475569",
            width=100, height=38, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=12)
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row, text=tr("Confirm Restock"),
            command=self._confirm,
            fg_color="#16a34a", hover_color="#22c55e",
            font=ctk.CTkFont(family="Segoe UI",
                             size=13, weight="bold"),
            width=160, height=38, corner_radius=8
        ).pack(side="right")

    def _confirm(self):
        entries = []
        for var_id, qty_var in self._qty_vars:
            raw = qty_var.get().strip()
            if not raw:
                continue   # blank = skip this variation
            try:
                qty = int(raw)
                if qty < 0:
                    raise ValueError
            except ValueError:
                from tkinter import messagebox
                messagebox.showerror(
                    "Invalid Quantity",
                    f"Please enter a whole number ≥ 0 for each variation.",
                    parent=self)
                return
            if qty > 0:
                entries.append((var_id, qty))

        if not entries:
            from tkinter import messagebox
            messagebox.showwarning(
                tr("Nothing to Restock"),
                tr("err_nothing_restock"),
                parent=self)
            return

        try:
            self._db.restock_all_variations(
                self.product["id"], entries)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Database Error", str(e), parent=self)
            return

        total_added = sum(q for _, q in entries)
        from tkinter import messagebox
        messagebox.showinfo(
            tr("Restock Complete"),
            f"Added {total_added} unit(s) across "
            f"{len(entries)} variation(s).",
            parent=self)

        if callable(self.on_success):
            self.on_success()
        self.destroy()


# ─────────────────────────────────────────────────────────────────────────────
# Standalone demo
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import random

    demo_conn = sqlite3.connect(":memory:")
    demo_conn.executescript("""
        CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, category TEXT NOT NULL,
            image_path TEXT, price REAL DEFAULT 0.0
        );
        CREATE TABLE variations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            size TEXT NOT NULL, color TEXT NOT NULL, quantity INTEGER NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
        CREATE TABLE sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            variation_id INTEGER NOT NULL,
            quantity_sold INTEGER NOT NULL,
            total_price REAL NOT NULL,
            sold_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (variation_id) REFERENCES variations(id)
        );
    """)

    sample = [
        ("Classic White Tee",  "T-Shirts",  1990),
        ("Slim Fit Chinos",    "Trousers",  4990),
        ("Oversized Hoodie",   "Sweaters",  6490),
        ("Floral Summer Dress","Dresses",   7490),
        ("Denim Jacket",       "Jackets",   8990),
        ("Pleated Midi Skirt", "Skirts",    4490),
    ]
    colors = ["Black", "White", "Navy", "Red", "Olive"]
    sizes  = ["XS", "S", "M", "L", "XL", "32", "34", "36"]

    cur = demo_conn.cursor()
    for name, cat, price in sample:
        cur.execute(
            "INSERT INTO products (name, category, price) VALUES (?,?,?)",
            (name, cat, price))
        pid = cur.lastrowid
        for _ in range(random.randint(2, 4)):
            cur.execute(
                "INSERT INTO variations "
                "(product_id, size, color, quantity) VALUES (?,?,?,?)",
                (pid, random.choice(sizes), random.choice(colors),
                 random.randint(0, 15)))
    demo_conn.commit()

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    root = ctk.CTk()
    root.title("Product Gallery v5  —  Dashboard Integration Demo")
    root.geometry("980x820")
    root.configure(fg_color=th("BG_PAGE"))

    # ── Dashboard header (wired to the same DB connection) ────────────────
    from views.dashboard import DashboardHeader
    hud = DashboardHeader(root, conn=demo_conn)
    hud.pack(fill="x")

    # ── Gallery — pass dashboard=hud so every action auto-refreshes it ───
    gallery = ProductGallery(root, conn=demo_conn, columns=3, dashboard=hud)
    gallery.pack(fill="both", expand=True, padx=10, pady=10)
    root.mainloop()