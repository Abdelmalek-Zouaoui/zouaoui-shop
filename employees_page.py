"""
views/employees_page.py
────────────────────────────────────────────────────────────────────────────
EmployeesPage  —  Admin-only staff account management.

Layout
──────
  ┌──────────────────────────────────────────────────────┐
  │  HEADER  title · + Add Employee button               │
  ├──────────────────────────────────────────────────────┤
  │  USER CARDS  (one card per account)                  │
  │  ┌───────────────────────────────────────────────┐   │
  │  │ 👤 username   ROLE badge   [Edit]  [Delete]   │   │
  │  └───────────────────────────────────────────────┘   │
  └──────────────────────────────────────────────────────┘
  Add / Edit opens a modal CTkToplevel form.
"""

import customtkinter as ctk
from app_theme import th, ACCENT, ACCENT_HV, is_light, FONT_UI, FONT_MONO
from tkinter import messagebox
from translations import tr



def _ui(size, bold=False):
    return ctk.CTkFont(family=FONT_UI, size=size,
                       weight="bold" if bold else "normal")


# ─────────────────────────────────────────────────────────────────────────────
class EmployeesPage(ctk.CTkFrame):
    """
    Admin-only employee management page.

    Constructor matches dashboard page factory:
        EmployeesPage(parent, db_manager=db)
    """

    def __init__(self, parent, db_manager=None, **kw):
        super().__init__(parent, fg_color=th("BG_PAGE"), corner_radius=0, **kw)
        self._db = db_manager
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_body()
        self.refresh()
        from translations import on_language_change, off_language_change
        on_language_change(self._relabel)
        self.bind('<Destroy>', lambda _e: off_language_change(self._relabel))

    # ── Header ────────────────────────────────────────────────────────────────

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=th("BG_HEADER"), corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)

        self._lbl_title = ctk.CTkLabel(
            hdr, text=tr("Employee Management"),
            font=_ui(18, bold=True), text_color=th("FG_PRIMARY"), anchor="w")
        self._lbl_title.grid(row=0, column=0, padx=(20, 0), pady=16, sticky="w")

        ctk.CTkButton(
            hdr, text=tr(tr("Add New Employee")),
            command=self._open_add,
            height=36, width=150,
            fg_color=th("GREEN"), hover_color=th("GREEN_HV"),
            font=_ui(12, bold=True), corner_radius=8,
        ).grid(row=0, column=1, padx=20, pady=16, sticky="e")

    # ── Body (scrollable card list) ───────────────────────────────────────────

    def _build_body(self):
        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_button_color=th("BORDER"),
            scrollbar_button_hover_color=ACCENT)
        self._scroll.grid(row=1, column=0, sticky="nsew", padx=20, pady=16)
        self._scroll.grid_columnconfigure(0, weight=1)

    # ── Refresh ───────────────────────────────────────────────────────────────

    def refresh(self):
        for w in self._scroll.winfo_children():
            w.destroy()

        if self._db is None:
            return

        users = self._db.get_all_users()

        if not users:
            ctk.CTkLabel(
                self._scroll,
                text=tr("No employees"),
                font=_ui(13), text_color=th("FG_MUTED"),
            ).pack(pady=60)
            return

        for user in users:
            self._make_card(user)

    def _make_card(self, user: dict):
        card = ctk.CTkFrame(
            self._scroll, fg_color=th("BG_CARD"), corner_radius=12,
                 border_width=1, border_color=th("BORDER"))
        card.pack(fill="x", pady=5)
        card.grid_columnconfigure(1, weight=1)

        # Avatar circle
        role   = user["role"]
        av_bg  = ACCENT if role == "admin" else th("GREEN")
        avatar = ctk.CTkFrame(card, fg_color=av_bg,
                              width=44, height=44, corner_radius=22)
        avatar.grid(row=0, column=0, padx=(16, 12), pady=14)
        avatar.pack_propagate(False)
        ctk.CTkLabel(avatar,
                     text="A" if role == "admin" else "E",
                     font=_ui(16, bold=True),
                     text_color="#fff").pack(expand=True)

        # Name + role badge
        info = ctk.CTkFrame(card, fg_color="transparent")
        info.grid(row=0, column=1, sticky="w")

        ctk.CTkLabel(info, text=user["username"],
                     font=_ui(14, bold=True),
                     text_color=th("FG_PRIMARY"), anchor="w").pack(anchor="w")

        badge_bg = "#1d4ed8" if role == "admin" else "#065f46"
        badge_fg = "#bfdbfe" if role == "admin" else "#6ee7b7"
        ctk.CTkLabel(info,
                     text=f"  {role.upper()}  ",
                     font=_ui(9, bold=True),
                     fg_color=badge_bg, text_color=badge_fg,
                     corner_radius=4).pack(anchor="w", pady=(2, 0))

        # Action buttons
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.grid(row=0, column=2, padx=16)

        ctk.CTkButton(
            btn_frame, text="✏  Edit",
            command=lambda u=user: self._open_edit(u),
            width=80, height=32,
            fg_color="#1D4ED8", hover_color="#2563EB",
            font=_ui(11), corner_radius=6,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_frame, text="🗑",
            command=lambda u=user: self._confirm_delete(u),
            width=36, height=32,
            fg_color=th("RED_BG"), hover_color=th("RED_HV"),
            font=_ui(13), corner_radius=6,
        ).pack(side="left")

    # ── Open Add / Edit forms ─────────────────────────────────────────────────

    def _relabel(self):
        if hasattr(self, '_lbl_title'):
            self._lbl_title.configure(text=tr('Employee Management'))
        if hasattr(self, '_btn_add'):
            self._btn_add.configure(text=tr('Add Employee'))
        self.refresh()

    def _open_add(self):
        _UserForm(self, self._db, on_save=self.refresh)

    def _open_edit(self, user: dict):
        _UserForm(self, self._db, user_data=user, on_save=self.refresh)

    # ── Delete ────────────────────────────────────────────────────────────────

    def _confirm_delete(self, user: dict):
        if not messagebox.askyesno(
                tr("Delete Employee"),
                f"Delete account  '{user['username']}'?\n"
                "This cannot be undone.",
                icon="warning"):
            return
        try:
            self._db.delete_user(user["id"])
            self.refresh()
        except ValueError as e:
            messagebox.showerror("Cannot Delete", str(e))
        except Exception as e:
            messagebox.showerror("Database Error", str(e))


# ─────────────────────────────────────────────────────────────────────────────
class _UserForm(ctk.CTkToplevel):
    """
    Modal form for adding or editing an employee account.

    Add mode  : user_data=None
    Edit mode : user_data = {id, username, role}
    """

    def __init__(self, parent, db_manager, user_data=None, on_save=None):
        super().__init__(parent)
        self._db        = db_manager
        self._user      = user_data
        self._on_save   = on_save
        self.edit_mode  = user_data is not None

        self.title(tr(tr("Edit Employee")) if self.edit_mode else tr("Add New Employee"))
        self.geometry("420x480")
        self.resizable(False, False)
        self.configure(fg_color="#0f172a")
        self.grab_set()

        self._build()

    def _build(self):
        # Title bar
        tb = ctk.CTkFrame(self, fg_color="#080e1c", corner_radius=0)
        tb.pack(fill="x")
        ctk.CTkLabel(
            tb,
            text="✏  Edit Employee" if self.edit_mode
                 else "➕  Add New Employee",
            font=_ui(15, bold=True), text_color=th("FG_PRIMARY"), anchor="w"
        ).pack(anchor="w", padx=20, pady=14)

        # Form card
        card = ctk.CTkFrame(self, fg_color=th("BG_CARD"), corner_radius=10,
                 border_width=1, border_color=th("BORDER"))
        card.pack(fill="x", padx=20, pady=(16, 0))

        g = ctk.CTkFrame(card, fg_color="transparent")
        g.pack(fill="x", padx=16, pady=16)
        g.grid_columnconfigure(1, weight=1)

        def lbl(row, text):
            ctk.CTkLabel(g, text=text, font=_ui(11),
                         text_color=th("FG_MUTED"), anchor="w"
                         ).grid(row=row, column=0, sticky="w",
                                padx=(0, 12), pady=6)

        def ent(row, placeholder="", show=""):
            e = ctk.CTkEntry(
                g, height=36, placeholder_text=placeholder,
                show=show,
                fg_color=th("BG_ENTRY"), border_color=th("BORDER_INPUT"), border_width=1,
                text_color=th("FG_PRIMARY"), font=_ui(12),
                placeholder_text_color=th("FG_MUTED"))
            e.grid(row=row, column=1, sticky="ew", pady=6)
            return e

        lbl(0, "Username *")
        self._ent_user = ent(0, "e.g. john_doe")

        lbl(1, "Role *")
        self._role_var = ctk.StringVar(
            value=self._user["role"] if self.edit_mode else "employee")
        role_menu = ctk.CTkOptionMenu(
            g, values=["employee", "admin"],
            variable=self._role_var,
            fg_color=th("BG_ENTRY"), button_color=ACCENT,
            button_hover_color=ACCENT_HV,
            dropdown_fg_color="#1e293b",
            text_color=th("FG_PRIMARY"), font=_ui(12),
            height=36)
        role_menu.grid(row=1, column=1, sticky="ew", pady=6)

        lbl(2, "Password *" if not self.edit_mode else "New Password")
        self._ent_pass = ent(
            2,
            placeholder="Enter password" if not self.edit_mode
                        else "Leave blank to keep current",
            show="●")

        lbl(3, "Confirm Password")
        self._ent_confirm = ent(
            3,
            placeholder="Re-enter password",
            show="●")

        # Pre-fill username in edit mode
        if self.edit_mode:
            self._ent_user.insert(0, self._user["username"])

        # Status
        self._status = ctk.CTkLabel(
            self, text="", font=_ui(11),
            text_color="#f87171", wraplength=360)
        self._status.pack(padx=20, pady=(10, 0))

        # Save button
        ctk.CTkButton(
            self,
            text=tr("Save"),
            command=self._save,
            height=44, fg_color=th("GREEN"), hover_color=th("GREEN_HV"),
            font=_ui(13, bold=True), corner_radius=10,
        ).pack(fill="x", padx=20, pady=16)

    def _save(self):
        username = self._ent_user.get().strip()
        role     = self._role_var.get()
        password = self._ent_pass.get()
        confirm  = self._ent_confirm.get()

        if not username:
            self._status.configure(text=tr("err_username_req"))
            return

        if not self.edit_mode and not password:
            self._status.configure(text=tr("err_password_req"))
            return

        if password and password != confirm:
            self._status.configure(text=tr("err_passwords_no_match"))
            return

        if password and len(password) < 4:
            self._status.configure(
                text="⚠  Password must be at least 4 characters.")
            return

        try:
            if self.edit_mode:
                self._db.update_user(
                    self._user["id"], username, role,
                    new_password=password or None)
            else:
                self._db.add_user(username, password, role)
        except Exception as e:
            self._status.configure(text=f"⚠  {e}")
            return

        if self._on_save:
            self._on_save()
        self.destroy()