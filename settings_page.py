"""
views/settings_page.py
────────────────────────────────────────────────────────────────────────────
SettingsPage  —  Admin-only app configuration.

Sections
────────
  1. Shop Info        — shop name, currency symbol
  2. Inventory        — low-stock threshold, history retention days
  3. Language         — Arabic / French / English UI labels (future use)
  4. Security         — change current user's password
  5. Backup           — one-click DB backup to a chosen folder
  6. Danger Zone      — clear all sales history
────────────────────────────────────────────────────────────────────────────
"""

import os
import customtkinter as ctk
from app_theme import th, ACCENT, ACCENT_HV, is_light, FONT_UI
from tkinter import filedialog, messagebox
from translations import tr, set_language

# ── Design tokens ─────────────────────────────────────────────────────────────


def _ui(size, bold=False):
    return ctk.CTkFont(family=FONT_UI, size=size,
                       weight="bold" if bold else "normal")


# ─────────────────────────────────────────────────────────────────────────────
class SettingsPage(ctk.CTkFrame):
    """
    Full settings page.  Constructor matches dashboard page factory:
        SettingsPage(parent, db_manager=db)

    Also accepts an optional `current_user` kwarg (username string) so the
    password-change section knows whose password to update.
    """

    LANGUAGES = {"English": "en", "Français": "fr", "العربية": "ar"}

    def __init__(self, parent, db_manager=None,
                 current_user: str = "admin", **kw):
        super().__init__(parent, fg_color=th("BG_PAGE"), corner_radius=0, **kw)
        self._db           = db_manager
        self._current_user = current_user

        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_body()
        self._load_settings()
        from translations import on_language_change, off_language_change
        on_language_change(self._relabel)
        self.bind('<Destroy>', lambda _e: off_language_change(self._relabel))

    # ── Header ────────────────────────────────────────────────────────────────

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=th("BG_HEADER"), corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)

        self._lbl_title = ctk.CTkLabel(
            hdr, text=tr("Settings"),
            font=_ui(18, bold=True), text_color=th("FG_PRIMARY"), anchor="w")
        self._lbl_title.grid(row=0, column=0, padx=(20, 0), pady=16, sticky="w")

        ctk.CTkLabel(
            hdr, text=tr("Settings subtitle"),
            font=_ui(11), text_color=th("FG_MUTED"), anchor="e"
        ).grid(row=0, column=1, padx=(0, 20), pady=16, sticky="e")

    # ── Body (scrollable) ─────────────────────────────────────────────────────

    def _build_body(self):
        scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_button_color=th("BORDER"),
            scrollbar_button_hover_color=ACCENT)
        scroll.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        scroll.grid_columnconfigure(0, weight=1)

        self._build_shop_info(scroll)
        self._build_inventory(scroll)
        self._build_language(scroll)
        self._build_appearance(scroll)
        self._build_security(scroll)
        self._build_backup(scroll)
        self._build_danger(scroll)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _section(self, parent, title, subtitle=""):
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 4))
        ctk.CTkLabel(hdr, text=title,
                     font=_ui(11, bold=True), text_color="#64748b",
                     anchor="w").pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(hdr, text=subtitle,
                         font=_ui(10), text_color=th("SECTION_LABEL"),
                         anchor="w").pack(anchor="w")

    def _card(self, parent, border_color=None):
        f = ctk.CTkFrame(parent, fg_color=th("BG_CARD"), corner_radius=12,
                         border_width=1, border_color=border_color)
        f.pack(fill="x", padx=24, pady=(0, 4))
        return f

    def _row(self, card, label, widget_factory):
        """Creates a label-on-left, widget-on-right row inside a card."""
        r = ctk.CTkFrame(card, fg_color="transparent")
        r.pack(fill="x", padx=16, pady=10)
        r.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(r, text=label, font=_ui(12),
                     text_color=th("FG_PRIMARY"), anchor="w"
                     ).grid(row=0, column=0, sticky="w", padx=(0, 16))
        w = widget_factory(r)
        w.grid(row=0, column=1, sticky="e")
        return w

    def _entry_row(self, card, label, placeholder=""):
        r = ctk.CTkFrame(card, fg_color="transparent")
        r.pack(fill="x", padx=16, pady=10)
        r.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(r, text=label, font=_ui(12),
                     text_color=th("FG_PRIMARY"), anchor="w"
                     ).grid(row=0, column=0, sticky="w", padx=(0, 16))
        e = ctk.CTkEntry(r, height=34, placeholder_text=placeholder,
                         fg_color=th("BG_ENTRY"), border_color=th("BORDER_INPUT"),
                         border_width=1, text_color=th("FG_PRIMARY"),
                         font=_ui(12), width=220,
                         placeholder_text_color=th("FG_MUTED"))
        e.grid(row=0, column=1, sticky="e")
        return e

    def _divider(self, card):
        ctk.CTkFrame(card, height=1, fg_color=th("BORDER"),
                     corner_radius=0).pack(fill="x", padx=12)

    def _save_btn(self, card, command, text="💾  Save"):
        ctk.CTkButton(
            card, text=text, command=command,
            height=36, width=120,
            fg_color=th("GREEN"), hover_color=th("GREEN_HV"),
            font=_ui(12, bold=True), corner_radius=8,
        ).pack(anchor="e", padx=16, pady=(6, 14))

    # ── Section 1 — Shop Info ─────────────────────────────────────────────────

    def _build_shop_info(self, parent):
        self._section(parent, tr("SHOP INFO"), tr("shop_info_sub"))
        card = self._card(parent)

        self._ent_shop_name = self._entry_row(
            card, tr("Shop Name"), "e.g. Zouaoui Shop")
        self._divider(card)
        self._ent_currency = self._entry_row(
            card, tr("Currency Symbol"), "e.g. DA")
        self._save_btn(card, self._save_shop_info)

    def _save_shop_info(self):
        name = self._ent_shop_name.get().strip()
        curr = self._ent_currency.get().strip()
        if not name:
            messagebox.showerror("Missing Field", "Shop name cannot be empty.")
            return
        if not curr:
            messagebox.showerror("Missing Field", "Currency cannot be empty.")
            return
        self._db.set_setting("shop_name", name)
        self._db.set_setting("currency",  curr)
        messagebox.showinfo(tr("Saved"), tr("shop_info_saved"))

    # ── Section 2 — Inventory ─────────────────────────────────────────────────

    def _build_inventory(self, parent):
        self._section(parent, tr("INVENTORY"), tr("inventory_sub"))
        card = self._card(parent)

        self._ent_low_stock = self._entry_row(
            card, tr("Low Stock Alert"), "e.g. 5")
        self._divider(card)
        self._ent_history_days = self._entry_row(
            card, tr("Keep Sales History"), "e.g. 30")
        self._save_btn(card, self._save_inventory)

    def _save_inventory(self):
        ls = self._ent_low_stock.get().strip()
        hd = self._ent_history_days.get().strip()
        try:
            ls_val = int(ls)
            if ls_val < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid", "Low stock threshold must be a "
                                 "whole number ≥ 1.")
            return
        try:
            hd_val = int(hd)
            if hd_val < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid", "History days must be a whole "
                                 "number ≥ 1.")
            return
        self._db.set_setting("low_stock_threshold", str(ls_val))
        self._db.set_setting("history_days",         str(hd_val))
        messagebox.showinfo(tr("Saved"), tr("inventory_saved"))

    # ── Section 3 — Language ──────────────────────────────────────────────────

    def _build_language(self, parent):
        self._section(parent, tr("LANGUAGE"), tr("language_sub"))
        card = self._card(parent)

        self._lang_var = ctk.StringVar(value="English")

        def make_seg(r):
            s = ctk.CTkSegmentedButton(
                r,
                values=list(self.LANGUAGES.keys()),
                variable=self._lang_var,
                font=_ui(12),
                selected_color=ACCENT,
                selected_hover_color=ACCENT_HV,
                height=34)
            return s

        self._row(card, tr("Interface Language"), make_seg)
        self._save_btn(card, self._save_language)

    def _save_language(self):
        label = self._lang_var.get()
        code  = self.LANGUAGES.get(label, "en")
        self._db.set_setting("language", code)
        set_language(code)
        messagebox.showinfo(tr("Saved"), tr("language_saved").format(label))

    # ── Section 4 — Security ──────────────────────────────────────────────────

    def _build_appearance(self, parent):
        self._section(parent, tr("APPEARANCE"), tr("appearance_sub"))
        card = self._card(parent)

        # Theme toggle row
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=16)
        row.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(row, text=tr("App Theme"),
                     font=_ui(12), text_color=th("FG_PRIMARY"), anchor="w"
                     ).grid(row=0, column=0, sticky="w", padx=(0, 16))

        self._theme_var = ctk.StringVar(value="Dark")
        theme_seg = ctk.CTkSegmentedButton(
            row,
            values=[tr("Dark"), tr("Light"), tr("System")],
            variable=self._theme_var,
            font=_ui(12),
            selected_color=ACCENT,
            selected_hover_color="#2563EB",
            height=34,
            command=self._apply_theme)
        theme_seg.grid(row=0, column=1, sticky="e")
        self._theme_seg = theme_seg

    def _apply_theme(self, value: str = None):
        label = self._theme_var.get()
        mapping = {
            tr("Dark"):   "dark",
            tr("Light"):  "light",
            tr("System"): "system",
        }
        mode = mapping.get(label, "dark")
        ctk.set_appearance_mode(mode)
        self._db.set_setting("appearance", mode)
        # Fire the observer bus so all pages refresh their colors
        from translations import _notify_observers
        _notify_observers()

    def _build_security(self, parent):
        self._section(parent, tr("SECURITY"), tr("security_sub"))
        card = self._card(parent)

        def pw_entry(r, label, ph):
            f = ctk.CTkFrame(card, fg_color="transparent")
            f.pack(fill="x", padx=16, pady=8)
            f.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(f, text=label, font=_ui(12),
                         text_color=th("FG_PRIMARY"), anchor="w"
                         ).grid(row=0, column=0, sticky="w", padx=(0, 16))
            e = ctk.CTkEntry(f, height=34, placeholder_text=ph,
                             show="●",
                             fg_color=th("BG_ENTRY"), border_color=th("BORDER_INPUT"),
                             border_width=1, text_color=th("FG_PRIMARY"),
                             font=_ui(12), width=220,
                             placeholder_text_color=th("FG_MUTED"))
            e.grid(row=0, column=1, sticky="e")
            return e

        self._ent_old_pw  = pw_entry(card, tr("Current Password"),
                                     "Enter current password")
        self._divider(card)
        self._ent_new_pw  = pw_entry(card, "New Password",
                                     tr("err_pw_short"))
        self._divider(card)
        self._ent_conf_pw = pw_entry(card, "Confirm New Password",
                                     tr("Confirm New Password"))

        self._pw_status = ctk.CTkLabel(
            card, text="", font=_ui(11),
            text_color=th("RED_FG"), anchor="w")
        self._pw_status.pack(anchor="w", padx=16, pady=(4, 0))

        self._save_btn(card, self._save_password, text=tr("Change Password"))

    def _save_password(self):
        old  = self._ent_old_pw.get()
        new  = self._ent_new_pw.get()
        conf = self._ent_conf_pw.get()

        if not old:
            self._pw_status.configure(
                text="⚠  Current password is required.", text_color=th("RED_FG"))
            return
        if not new:
            self._pw_status.configure(
                text="⚠  New password is required.", text_color=th("RED_FG"))
            return
        if len(new) < 4:
            self._pw_status.configure(
                text="⚠  Password must be at least 4 characters.",
                text_color=th("RED_FG"))
            return
        if new != conf:
            self._pw_status.configure(
                text="⚠  Passwords do not match.", text_color=th("RED_FG"))
            return

        ok = self._db.change_password(self._current_user, old, new)
        if not ok:
            self._pw_status.configure(
                text="✕  Current password is incorrect.", text_color=th("RED_FG"))
            return

        self._pw_status.configure(
            text=tr("pw_changed_ok"), text_color=th("GREEN_FG"))
        self._ent_old_pw.delete(0, "end")
        self._ent_new_pw.delete(0, "end")
        self._ent_conf_pw.delete(0, "end")

    # ── Section 5 — Backup ────────────────────────────────────────────────────

    def _build_backup(self, parent):
        self._section(parent, tr("BACKUP"), tr("backup_sub"))
        card = self._card(parent)

        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(fill="x", padx=16, pady=(14, 6))
        ctk.CTkLabel(
            info,
            text=tr("backup_desc"),
            font=_ui(11), text_color=th("FG_MUTED"), justify="left", anchor="w"
        ).pack(anchor="w")

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(4, 14))

        self._backup_status = ctk.CTkLabel(
            btn_row, text="", font=_ui(11),
            text_color=th("GREEN_FG"), anchor="w")
        self._backup_status.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            btn_row, text=tr("Backup Now"),
            command=self._do_backup,
            height=36, width=140,
            fg_color=ACCENT, hover_color=ACCENT_HV,
            font=_ui(12, bold=True), corner_radius=8,
        ).pack(side="right")

    def _do_backup(self):
        dest_dir = filedialog.askdirectory(title=tr("Backup folder"))
        if not dest_dir:
            return
        try:
            from datetime import datetime
            stamp    = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"shop_backup_{stamp}.db"
            dest     = os.path.join(dest_dir, filename)
            self._db.backup_database(dest)
            self._backup_status.configure(
                text=f"✔  Saved: {filename}", text_color=th("GREEN_FG"))
        except Exception as e:
            messagebox.showerror("Backup Failed", str(e))

    # ── Section 6 — Danger Zone ───────────────────────────────────────────────

    def _build_danger(self, parent):
        self._section(parent, tr("DANGER ZONE"), tr("danger_sub"))
        card = self._card(parent, border_color=th("RED_HV"))

        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(fill="x", padx=16, pady=(14, 6))
        ctk.CTkLabel(
            info,
            text=tr("clear_history_desc"),
            font=_ui(11), text_color=th("FG_MUTED"), justify="left", anchor="w"
        ).pack(anchor="w")

        ctk.CTkButton(
            card, text=tr("Clear History"),
            command=self._clear_history,
            height=36, width=200,
            fg_color=th("RED_BG"), hover_color=th("RED_HV"),
            font=_ui(12, bold=True), corner_radius=8,
        ).pack(anchor="e", padx=16, pady=(4, 14))

    def _clear_history(self):
        if not messagebox.askyesno(
                "⚠  Confirm",
                tr("confirm_clear_history"),
                icon="warning"):
            return
        try:
            self._db.cursor.execute("DELETE FROM sales")
            self._db.conn.commit()
            messagebox.showinfo(tr("Saved"), tr("history_cleared"))
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ── Load saved settings into widgets ──────────────────────────────────────

    def _relabel(self):
        """Rebuild the page when language changes."""
        if hasattr(self, '_lbl_title'):
            self._lbl_title.configure(text=tr('Settings'))
        # Rebuild the scrollable body entirely so section labels update
        for w in self.winfo_children():
            # destroy scroll frame (row 1) and rebuild
            try:
                info = w.grid_info()
                if info.get('row') == 1:
                    w.destroy()
                    break
            except Exception:
                pass
        self._build_body()
        self._load_settings()

    def _load_settings(self):
        if self._db is None:
            return
        s = self._db.get_all_settings()

        self._ent_shop_name.delete(0, "end")
        self._ent_shop_name.insert(0, s.get("shop_name", "Zouaoui Shop"))

        self._ent_currency.delete(0, "end")
        self._ent_currency.insert(0, s.get("currency", "DA"))

        self._ent_low_stock.delete(0, "end")
        self._ent_low_stock.insert(0, s.get("low_stock_threshold", "5"))

        self._ent_history_days.delete(0, "end")
        self._ent_history_days.insert(0, s.get("history_days", "30"))

        lang_code = s.get("language", "en")
        rev = {v: k for k, v in self.LANGUAGES.items()}
        self._lang_var.set(rev.get(lang_code, "English"))

        # Appearance
        mode = s.get("appearance", "dark")
        mode_to_label = {"dark": tr("Dark"), "light": tr("Light"), "system": tr("System")}
        if hasattr(self, "_theme_var"):
            self._theme_var.set(mode_to_label.get(mode, tr("Dark")))