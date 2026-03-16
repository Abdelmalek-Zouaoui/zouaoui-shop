import os
import random
import subprocess
import customtkinter as ctk
from translations import tr
from app_theme import th, ACCENT, ACCENT_HV, FONT_UI
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

import barcode
from barcode.writer import ImageWriter

# ── Design tokens ─────────────────────────────────────────────────────────────
BG_WIN     = "#0f172a"
BG_FRAME   = "#1e293b"
BG_ENTRY   = "#0f172a"
BG_ROW     = "#162032"
BORDER     = "#334155"
ACCENT     = "#3B82F6"
ACCENT_HV  = "#2563EB"
GREEN      = "#10b981"
GREEN_HV   = "#059669"
RED        = "#7f1d1d"
RED_HV     = "#ef4444"
FG_PRIMARY = "#e2e8f0"
FG_MUTED   = "#94a3b8"
FONT_UI    = "Segoe UI"


def _ui(size, bold=False):
    return ctk.CTkFont(family=FONT_UI, size=size,
                       weight="bold" if bold else "normal")


class AddProductWindow(ctk.CTkToplevel):
    """
    Add / Edit product window with full variations + barcode preview.

    Add mode  : db_manager + optional on_save_callback
    Edit mode : db_manager + product_data + optional on_save_callback

    product_data keys (edit mode):
        id, name, category, price, barcode, image_path,
        variations -> [{id, size, color, quantity}, ...]
    """

    def __init__(self, parent, db_manager=None,
                 on_save_callback=None, product_data=None):
        super().__init__(parent)

        self.db               = db_manager
        self.on_save_callback = on_save_callback
        self.product_data     = product_data
        self.edit_mode        = product_data is not None
        self.image_path       = (product_data or {}).get("image_path")
        self._variation_rows  = []
        self._bc_photo        = None   # keep PIL reference alive

        self.title(tr("Edit Product") if self.edit_mode else tr("Add New Product"))
        self.geometry("580x860")
        self.resizable(False, True)
        self.configure(fg_color=th("BG_PAGE"))
        self.grab_set()
        self._build_ui()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        scroll = ctk.CTkScrollableFrame(self, fg_color=th("BG_PAGE"),
                                        scrollbar_button_color=th("BORDER"))
        scroll.pack(fill="both", expand=True)

        # Title bar
        tb = ctk.CTkFrame(scroll, fg_color=th("BG_HEADER"), corner_radius=0)
        tb.pack(fill="x", pady=(0, 18))
        ctk.CTkLabel(tb,
                     text="✏  Edit Product" if self.edit_mode
                          else "➕  Add New Product",
                     font=_ui(16, bold=True), text_color=th("FG_PRIMARY"),
                     anchor="w").pack(anchor="w", padx=24, pady=14)

        # ── Product info ──────────────────────────────────────────────────
        self._section(scroll, "PRODUCT INFO")
        info = self._card(scroll)
        g = ctk.CTkFrame(info, fg_color="transparent")
        g.pack(fill="x", padx=16, pady=16)
        g.grid_columnconfigure(1, weight=1)

        self._lbl(g, tr("Product Name *"), 0)
        self.name_entry = self._ent(g, 0, "e.g. Classic White Tee")

        self._lbl(g, tr("Category *"), 1)
        self.category_entry = self._ent(g, 1, "e.g. T-Shirts")

        self._lbl(g, tr("Price (DA) *"), 2)
        self.price_entry = self._ent(g, 2, "e.g. 1990")

        self._lbl(g, tr("Barcode"), 3)
        self.barcode_entry = self._ent(
            g, 3,
            "leave empty to auto-generate" if not self.edit_mode
            else "")

        if self.edit_mode:
            p = self.product_data
            self.name_entry.insert(0,     p.get("name", ""))
            self.category_entry.insert(0, p.get("category", ""))
            self.price_entry.insert(0,    str(p.get("price", "")))
            bc = p.get("barcode") or ""
            self.barcode_entry.insert(0,  bc)

        # Image picker
        img_row = ctk.CTkFrame(g, fg_color="transparent")
        img_row.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.img_label = ctk.CTkLabel(
            img_row,
            text=os.path.basename(self.image_path) if self.image_path
                 else "No image selected",
            font=_ui(11), text_color=th("FG_MUTED"), anchor="w")
        self.img_label.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            img_row, text=tr("Select Image"),
            command=self._select_image,
            width=140, height=30, fg_color=th("BORDER"),
            hover_color="#475569", font=_ui(11),
        ).pack(side="right")

        # ── Barcode preview (edit mode only) ──────────────────────────────
        if self.edit_mode:
            bc_val = (self.product_data or {}).get("barcode") or ""
            if bc_val:
                self._section(scroll, "CURRENT BARCODE")
                bc_card = self._card(scroll)
                self._build_barcode_preview(bc_card, bc_val)

        # ── Variations ───────────────────────────────────────────────────
        self._section(scroll, "VARIATIONS  (Size · Color · Quantity)")
        var_card = self._card(scroll)

        hdr = ctk.CTkFrame(var_card, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 2))
        for ci, (txt, w) in enumerate(
                [("Size", 110), ("Color", 140), ("Qty", 64), ("", 32)]):
            ctk.CTkLabel(hdr, text=txt, width=w,
                         font=_ui(10, bold=True),
                         text_color=th("FG_MUTED"), anchor="w"
                         ).grid(row=0, column=ci, padx=(0, 6))

        self._var_container = ctk.CTkFrame(var_card, fg_color="transparent")
        self._var_container.pack(fill="x", padx=14, pady=(0, 6))

        if self.edit_mode:
            for v in (self.product_data.get("variations") or []):
                self._add_row(size=v.get("size", ""),
                              color=v.get("color", ""),
                              qty=str(v.get("quantity", 0)),
                              var_id=v.get("id"))
        if not self._variation_rows:
            self._add_row()

        ctk.CTkButton(
            var_card, text=tr("Add Variation"),
            command=self._add_row,
            height=32, fg_color="transparent", hover_color=BG_ROW,
            border_width=1, border_color=ACCENT,
            text_color=ACCENT, font=_ui(12), corner_radius=8,
        ).pack(fill="x", padx=14, pady=(2, 14))

        # ── Options ───────────────────────────────────────────────────────
        self._section(scroll, "OPTIONS")
        opt = self._card(scroll)
        self.print_var = ctk.BooleanVar(value=not self.edit_mode)
        ctk.CTkCheckBox(
            opt, text=tr("Print barcode after saving"),
            variable=self.print_var,
            font=_ui(12), text_color=th("FG_PRIMARY"),
            fg_color=ACCENT, hover_color=ACCENT_HV,
        ).pack(anchor="w", padx=16, pady=14)

        # ── Save button ───────────────────────────────────────────────────
        ctk.CTkButton(
            scroll,
            text=tr("Update Product") if self.edit_mode else tr("Save"),
            command=self._save,
            height=46, fg_color=th("GREEN"), hover_color=th("GREEN_HV"),
            font=_ui(14, bold=True), corner_radius=10,
        ).pack(fill="x", padx=24, pady=(4, 28))

    # ── Barcode preview ───────────────────────────────────────────────────────

    def _build_barcode_preview(self, parent, bc_value: str):
        """Generate a barcode image and display it inside parent card."""
        try:
            tmp_dir = "temp_barcodes"
            os.makedirs(tmp_dir, exist_ok=True)
            tmp_path = os.path.join(tmp_dir, f"preview_{bc_value}")

            ean = barcode.get("ean13", bc_value[:12].ljust(12, "0"),
                              writer=ImageWriter())
            saved = ean.save(tmp_path)   # saves as .png

            pil_img = Image.open(saved).convert("RGBA")
            # Resize to fit card width nicely
            pil_img = pil_img.resize((400, 120), Image.LANCZOS)

            ctk_img = ctk.CTkImage(light_image=pil_img,
                                   dark_image=pil_img,
                                   size=(400, 120))
            self._bc_photo = ctk_img   # keep reference

            inner = ctk.CTkFrame(parent, fg_color="white", corner_radius=8)
            inner.pack(padx=16, pady=14)

            ctk.CTkLabel(inner, image=ctk_img, text="",
                         fg_color="white").pack(padx=12, pady=10)

            # Code number below image
            ctk.CTkLabel(parent,
                         text=f"Code: {bc_value}",
                         font=_ui(11), text_color=th("FG_MUTED"),
                         anchor="center").pack(pady=(0, 6))

            # Reprint button
            ctk.CTkButton(
                parent, text=tr("Reprint Barcode"),
                command=lambda: self._print_barcode(saved),
                height=30, width=160,
                fg_color=th("BORDER"), hover_color=th("BORDER_LIGHT"),
                font=_ui(11),
            ).pack(pady=(0, 14))

        except Exception as e:
            ctk.CTkLabel(parent,
                         text=f"Could not render barcode: {e}",
                         font=_ui(10), text_color="#ef4444"
                         ).pack(padx=16, pady=10)

    # ── Variation rows ────────────────────────────────────────────────────────

    def _add_row(self, size="", color="", qty="", var_id=None):
        frame = ctk.CTkFrame(self._var_container,
                             fg_color=th("BG_ROW"), corner_radius=6)
        frame.pack(fill="x", pady=3)

        size_e  = self._row_ent(frame, 0, size,  110, "M / 38 / XL")
        color_e = self._row_ent(frame, 1, color, 140, "Black / Red")
        qty_e   = self._row_ent(frame, 2, qty,    64, "0")

        del_btn = ctk.CTkButton(
            frame, text="✕", width=28, height=28,
            fg_color=th("RED_BG"), hover_color=th("RED_HV"),
            font=_ui(11, bold=True), corner_radius=6)
        del_btn.grid(row=0, column=3, padx=(4, 10), pady=6)

        row_d = {"frame": frame, "size": size_e,
                 "color": color_e, "qty": qty_e, "var_id": var_id}
        self._variation_rows.append(row_d)
        del_btn.configure(command=lambda r=row_d: self._del_row(r))

    def _row_ent(self, parent, col, value, width, ph):
        e = ctk.CTkEntry(parent, width=width, height=30,
                         placeholder_text=ph,
                         fg_color=th("BG_ENTRY"), border_color=th("BORDER_INPUT"),
                         border_width=1, text_color=th("FG_PRIMARY"),
                         font=_ui(11),
                         placeholder_text_color=th("FG_MUTED"))
        e.grid(row=0, column=col,
               padx=(10 if col == 0 else 0, 6), pady=6)
        if value:
            e.insert(0, str(value))
        return e

    def _del_row(self, row_d):
        if len(self._variation_rows) <= 1:
            messagebox.showwarning("Cannot Remove",
                                   "At least one variation row is required.",
                                   parent=self)
            return
        row_d["frame"].destroy()
        self._variation_rows.remove(row_d)

    # ── Widget helpers ────────────────────────────────────────────────────────

    def _section(self, parent, text):
        ctk.CTkLabel(parent, text=text, font=_ui(9, bold=True),
                     text_color="#475569", anchor="w"
                     ).pack(anchor="w", padx=24, pady=(6, 4))

    def _card(self, parent):
        f = ctk.CTkFrame(parent, fg_color=th("BG_CARD"), corner_radius=10,
                         border_width=1, border_color=th("BORDER"))
        f.pack(fill="x", padx=24, pady=(0, 16))
        return f

    def _lbl(self, parent, text, row):
        ctk.CTkLabel(parent, text=text, font=_ui(11),
                     text_color=th("FG_MUTED"), anchor="w"
                     ).grid(row=row, column=0, sticky="w",
                            padx=(0, 12), pady=5)

    def _ent(self, parent, row, placeholder=""):
        e = ctk.CTkEntry(parent, height=34,
                         placeholder_text=placeholder,
                         fg_color=th("BG_ENTRY"), border_color=th("BORDER_INPUT"),
                         border_width=1, text_color=th("FG_PRIMARY"),
                         font=_ui(12),
                         placeholder_text_color=th("FG_MUTED"))
        e.grid(row=row, column=1, sticky="ew", pady=5)
        return e

    # ── Image ─────────────────────────────────────────────────────────────────

    def _select_image(self):
        path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png *.jpg *.jpeg")])
        if path:
            self.image_path = path
            self.img_label.configure(text=os.path.basename(path),
                                     text_color=th("FG_PRIMARY"))

    # ── Barcode generation / printing ─────────────────────────────────────────

    def _gen_barcode(self):
        os.makedirs("temp_barcodes", exist_ok=True)
        code = "".join(str(random.randint(0, 9)) for _ in range(12))
        ean  = barcode.get("ean13", code, writer=ImageWriter())
        saved = ean.save(os.path.join("temp_barcodes", code))
        return code, saved

    def _print_barcode(self, file_path):
        try:
            if os.name == "nt":
                os.startfile(file_path, "print")
            else:
                subprocess.run(["lp", file_path])
        except Exception as e:
            messagebox.showerror("Printer Error", str(e), parent=self)

    # ── Collect & validate variations ─────────────────────────────────────────

    def _collect_variations(self):
        result = []
        for i, row in enumerate(self._variation_rows, 1):
            size  = row["size"].get().strip()
            color = row["color"].get().strip()
            qty_s = row["qty"].get().strip()

            if not size and not color and not qty_s:
                continue   # fully blank row → skip silently

            if not size:
                messagebox.showerror("Incomplete Variation",
                                     f"Row {i}: Size is required.",
                                     parent=self)
                return None
            if not color:
                messagebox.showerror("Incomplete Variation",
                                     f"Row {i}: Color is required.",
                                     parent=self)
                return None
            try:
                qty = int(qty_s) if qty_s else 0
                if qty < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Invalid Quantity",
                                     f"Row {i}: must be a whole number ≥ 0.",
                                     parent=self)
                return None

            result.append((size, color, qty, row.get("var_id")))
        return result

    # ── Save ──────────────────────────────────────────────────────────────────

    def _save(self):
        name     = self.name_entry.get().strip()
        category = self.category_entry.get().strip()
        price_s  = self.price_entry.get().strip()
        bc_value = self.barcode_entry.get().strip()

        if not name:
            messagebox.showerror("Missing Field",
                                 "Product Name is required.", parent=self)
            return
        if not category:
            messagebox.showerror("Missing Field",
                                 "Category is required.", parent=self)
            return
        if not price_s:
            messagebox.showerror("Missing Field",
                                 "Price is required.", parent=self)
            return
        try:
            price = float(price_s)
            if price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Price",
                                 "Price must be a positive number.",
                                 parent=self)
            return

        variations_raw = self._collect_variations()
        if variations_raw is None:
            return

        barcode_image = None
        try:
            if self.edit_mode:
                self._do_update(name, category, price, bc_value,
                                variations_raw)
            else:
                if not bc_value:
                    bc_value, barcode_image = self._gen_barcode()
                variations = [(s, c, q) for s, c, q, _ in variations_raw]
                self._do_insert(name, category, price, bc_value, variations)
                if self.print_var.get() and barcode_image:
                    self._print_barcode(barcode_image)
        except Exception:
            return   # error already shown

        if self.on_save_callback:
            self.on_save_callback()
        self.destroy()

    # ── Insert ────────────────────────────────────────────────────────────────

    def _do_insert(self, name, category, price, bc_value, variations):
        try:
            self.db.add_product(
                name=name, category=category, price=price,
                barcode=bc_value, image_path=self.image_path,
                variations=variations,
            )
            messagebox.showinfo(
                "Product Added",
                f"'{name}' saved with {len(variations)} variation(s).",
                parent=self)
        except Exception as e:
            messagebox.showerror("Database Error", str(e), parent=self)
            raise

    # ── Update ────────────────────────────────────────────────────────────────

    def _do_update(self, name, category, price, bc_value, variations_raw):
        try:
            pid = self.product_data["id"]
            cur = self.db.cursor

            # 1. Update the product header
            cur.execute(
                "UPDATE products "
                "SET name=?, category=?, price=?, barcode=?, image_path=? "
                "WHERE id=?",
                (name,
                 category,
                 price,
                 bc_value or self.product_data.get("barcode"),
                 self.image_path or self.product_data.get("image_path"),
                 pid)
            )

            # 2. IDs still present in the UI
            kept_ids = {r["var_id"] for r in self._variation_rows
                        if r["var_id"] is not None}

            # 3. Delete rows that were removed from the UI
            for v in (self.product_data.get("variations") or []):
                if v.get("id") not in kept_ids:
                    cur.execute("DELETE FROM variations WHERE id=?",
                                (v["id"],))

            # 4. UPDATE existing / INSERT new variations
            for size, color, qty, var_id in variations_raw:
                if var_id:
                    cur.execute(
                        "UPDATE variations "
                        "SET size=?, color=?, quantity=? WHERE id=?",
                        (size, color, qty, var_id))
                else:
                    cur.execute(
                        "INSERT INTO variations "
                        "(product_id, size, color, quantity) "
                        "VALUES (?,?,?,?)",
                        (pid, size, color, qty))

            # 5. Single commit for the whole update
            self.db.conn.commit()

            messagebox.showinfo("Product Updated",
                                f"'{name}' updated successfully.",
                                parent=self)
        except Exception as e:
            self.db.conn.rollback()
            messagebox.showerror("Database Error", str(e), parent=self)
            raise