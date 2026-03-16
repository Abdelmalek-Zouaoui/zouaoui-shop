"""
views/login_window.py
────────────────────────────────────────────────────────────────────────────
Full-screen split login.
Left  : fashion-style photo panel — loads from assets/login_bg.jpg if it
        exists, otherwise renders a rich PIL-generated gradient artwork.
Right : clean dark form panel.
────────────────────────────────────────────────────────────────────────────
TIP: Drop any fashion photo at  assets/login_bg.jpg  and it will be used
     automatically as the left-panel background.
"""

import os
import customtkinter as ctk
from typing import Callable
from PIL import Image, ImageDraw, ImageFilter
from translations import tr

# ── Palette ───────────────────────────────────────────────────────────────────
BG_RIGHT     = "#07111f"
ACCENT       = "#3B82F6"
ACCENT_HV    = "#2563EB"
GLASS        = "#0d1a2e"
BORDER       = "#1a2d45"
BORDER_LIGHT = "#243d57"
FG_PRIMARY   = "#f0f6ff"
FG_MUTED     = "#7a92a8"
FG_DIM       = "#334a5e"
FG_LABEL     = "#8ba3bb"
FG_ERROR     = "#f87171"
FG_SUCCESS   = "#34d399"
ENTRY_BG     = "#060f1c"
FONT_UI      = "Segoe UI"
FONT_MONO    = "Consolas"


def _ui(size, bold=False):
    return ctk.CTkFont(family=FONT_UI, size=size,
                       weight="bold" if bold else "normal")

def _mono(size, bold=True):
    return ctk.CTkFont(family=FONT_MONO, size=size,
                       weight="bold" if bold else "normal")


# ── Left panel image builder ───────────────────────────────────────────────────

def _make_left_image(w: int, h: int) -> Image.Image:
    """
    Build the left-panel background.
    Uses assets/login_bg.jpg if available, otherwise generates artwork.
    """
    bg_path = os.path.join("assets", "login_bg.jpg")
    if os.path.isfile(bg_path):
        try:
            img = Image.open(bg_path).convert("RGBA")
            # Resize to fill, crop centre
            ratio = max(w / img.width, h / img.height)
            new_w = int(img.width  * ratio)
            new_h = int(img.height * ratio)
            img = img.resize((new_w, new_h), Image.LANCZOS)
            left  = (new_w - w) // 2
            upper = (new_h - h) // 2
            img = img.crop((left, upper, left + w, upper + h))
            # Dark blue gradient overlay so text stays readable
            overlay = _make_overlay(w, h)
            img = Image.alpha_composite(img, overlay)
            return img
        except Exception:
            pass
    return _make_generated_art(w, h)


def _make_overlay(w: int, h: int) -> Image.Image:
    """Deep blue gradient overlay for photo mode."""
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    # Top-to-bottom: very dark at top and bottom, lighter in middle
    for y in range(h):
        t = y / h
        if t < 0.4:
            alpha = int(190 - t * 80)
        else:
            alpha = int(130 + (t - 0.4) * 250)
        alpha = min(220, alpha)
        draw.line([(0, y), (w, y)], fill=(4, 12, 30, alpha))
    # Left-to-right dark vignette
    for x in range(w):
        t = x / w
        alpha = int((1 - t) * 60)
        draw.line([(x, 0), (x, h)], fill=(4, 12, 30, alpha))
    return ov


def _make_generated_art(w: int, h: int) -> Image.Image:
    """
    Generated fashion-inspired artwork when no photo is available.
    Deep blue layered gradient with geometric light streaks.
    """
    img  = Image.new("RGBA", (w, h), (4, 8, 20, 255))
    draw = ImageDraw.Draw(img)

    # ── Background gradient (top=navy, bottom=very dark blue) ────────────
    for y in range(h):
        t = y / h
        r = int(4  + t * 3)
        g = int(8  + t * 6)
        b = int(20 + t * 10)
        draw.line([(0, y), (w, y)], fill=(r, g, b, 255))

    # ── Large radial glow (centre-left) ──────────────────────────────────
    for radius in range(420, 0, -4):
        alpha = int(38 * (1 - radius / 420))
        cx, cy = int(w * 0.35), int(h * 0.38)
        draw.ellipse(
            [cx - radius, cy - radius, cx + radius, cy + radius],
            fill=(30, 80, 200, alpha))

    # ── Secondary glow (bottom right) ────────────────────────────────────
    for radius in range(280, 0, -4):
        alpha = int(25 * (1 - radius / 280))
        cx, cy = int(w * 0.78), int(h * 0.78)
        draw.ellipse(
            [cx - radius, cy - radius, cx + radius, cy + radius],
            fill=(10, 40, 140, alpha))

    # ── Diagonal light streaks ────────────────────────────────────────────
    streaks = [
        (int(w*0.1), 0,   int(w*0.55), h,   (59, 130, 246, 18), 3),
        (int(w*0.3), 0,   int(w*0.75), h,   (59, 130, 246, 10), 2),
        (int(w*0.6), 0,   int(w*0.95), h,   (30,  80, 180, 12), 1),
        (0,          int(h*0.3), w, int(h*0.7), (20, 60, 160, 8), 2),
    ]
    for x1, y1, x2, y2, col, width in streaks:
        draw.line([(x1, y1), (x2, y2)], fill=col, width=width)

    # ── Dot grid (subtle) ─────────────────────────────────────────────────
    for gx in range(0, w, 38):
        for gy in range(0, h, 38):
            alpha = 18 if ((gx + gy) // 38) % 3 == 0 else 8
            draw.ellipse([gx-1, gy-1, gx+1, gy+1],
                         fill=(59, 130, 246, alpha))

    # ── Horizontal thin accent lines ──────────────────────────────────────
    for y_pos, alpha, thick in [
        (int(h * 0.62), 35, 1),
        (int(h * 0.63), 15, 1),
        (int(h * 0.18), 20, 1),
    ]:
        draw.line([(int(w*0.08), y_pos), (int(w*0.92), y_pos)],
                  fill=(59, 130, 246, alpha), width=thick)

    # Soft blur for depth
    img = img.filter(ImageFilter.GaussianBlur(radius=1.2))
    return img


# ─────────────────────────────────────────────────────────────────────────────

class LoginWindow(ctk.CTkFrame):

    SHAKE_STEPS = 7
    SHAKE_DIST  = 16
    SHAKE_DELAY = 28

    def __init__(self, parent: ctk.CTk, db_manager,
                 on_login_success: Callable[[str], None], **kw):
        super().__init__(parent, fg_color="#04081a", corner_radius=0, **kw)
        self._db          = db_manager
        self._on_success  = on_login_success
        self._shake_count = 0
        self._bg_ref      = None   # keep PIL ref alive

        self.place(x=0, y=0, relwidth=1, relheight=1)
        parent.after(50, lambda: parent.state("zoomed"))

        self._build()
        # Rebuild left image after window is sized
        parent.after(200, self._render_left_image)
        parent.bind("<Return>", lambda _e: self._attempt_login())

    # ── Root layout ────────────────────────────────────────────────────────────

    def _build(self):
        self.grid_columnconfigure(0, weight=55)
        self.grid_columnconfigure(1, weight=45)
        self.grid_rowconfigure(0, weight=1)
        self._build_left()
        self._build_right()

    # ── Left panel ─────────────────────────────────────────────────────────────

    def _build_left(self):
        self._left = ctk.CTkFrame(self, fg_color="#04081a", corner_radius=0)
        self._left.grid(row=0, column=0, sticky="nsew")
        self._left.grid_rowconfigure(0, weight=1)
        self._left.grid_columnconfigure(0, weight=1)

        # Background image label (fills entire left panel)
        self._bg_label = ctk.CTkLabel(self._left, text="",
                                      fg_color="#04081a")
        self._bg_label.grid(row=0, column=0, sticky="nsew")

        # Overlay content (placed on top of image)
        overlay = ctk.CTkFrame(self._left, fg_color="transparent")
        overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        overlay.grid_rowconfigure(0, weight=1)
        overlay.grid_columnconfigure(0, weight=1)

        content = ctk.CTkFrame(overlay, fg_color="transparent")
        content.place(relx=0.5, rely=0.5, anchor="center")

        # Logo badge
        logo_ring = ctk.CTkFrame(content, fg_color="#1a3a6e",
                                 width=100, height=100, corner_radius=999)
        logo_ring.pack(pady=(0, 24))
        logo_ring.pack_propagate(False)
        logo_inner = ctk.CTkFrame(logo_ring, fg_color=ACCENT,
                                  width=80, height=80, corner_radius=999)
        logo_inner.place(relx=0.5, rely=0.5, anchor="center")
        logo_inner.pack_propagate(False)
        ctk.CTkLabel(logo_inner, text="👗",
                     font=ctk.CTkFont(size=38)).pack(expand=True)

        # App name
        ctk.CTkLabel(content, text=tr("app_title"),
                     font=_mono(34, bold=True),
                     text_color="#f0f6ff").pack()

        # Tagline
        ctk.CTkLabel(content, text=tr("app_subtitle"),
                     font=_ui(14), text_color="#8bafc8").pack(pady=(6, 28))

        # Divider
        ctk.CTkFrame(content, height=1, fg_color="#1e3a5a",
                     width=320).pack(pady=(0, 24))

        # Quote
        ctk.CTkLabel(content,
                     text='"Style is a way to say who you are\nwithout having to speak."',
                     font=_ui(13), text_color="#5a7a9a",
                     justify="center").pack()

        ctk.CTkLabel(content, text="— Rachel Zoe",
                     font=_ui(11), text_color="#3a5a7a"
                     ).pack(pady=(6, 0))

        # Bottom version
        ctk.CTkLabel(overlay, text=tr("version"),
                     font=_ui(10), text_color="#1e3a5a"
                     ).place(relx=0.5, rely=0.96, anchor="center")

    def _render_left_image(self):
        """Called after window is sized — renders the background image."""
        try:
            self._left.update_idletasks()
            w = self._left.winfo_width()
            h = self._left.winfo_height()
            if w < 100 or h < 100:
                self.after(200, self._render_left_image)
                return
            pil_img  = _make_left_image(w, h)
            ctk_img  = ctk.CTkImage(light_image=pil_img,
                                    dark_image=pil_img, size=(w, h))
            self._bg_ref = ctk_img
            self._bg_label.configure(image=ctk_img)
        except Exception:
            pass

    # ── Right panel ────────────────────────────────────────────────────────────

    def _build_right(self):
        right = ctk.CTkFrame(self, fg_color=BG_RIGHT, corner_radius=0,
                             border_width=1, border_color=BORDER)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(0, weight=1)
        right.grid_columnconfigure(0, weight=1)

        self._form = ctk.CTkFrame(right, fg_color="transparent")
        self._form.grid(row=0, column=0)

        # Heading
        ctk.CTkLabel(self._form, text="Welcome back 👋",
                     font=_ui(30, bold=True),
                     text_color=FG_PRIMARY, anchor="w"
                     ).pack(anchor="w")
        ctk.CTkLabel(self._form,
                     text="Sign in to your account to continue.",
                     font=_ui(14), text_color=FG_MUTED, anchor="w"
                     ).pack(anchor="w", pady=(4, 40))

        # Username
        ctk.CTkLabel(self._form, text=tr("USERNAME"),
                     font=_ui(10, bold=True),
                     text_color=FG_LABEL, anchor="w"
                     ).pack(anchor="w", pady=(0, 7))
        self._user_entry = ctk.CTkEntry(
            self._form,
            placeholder_text=tr("Enter username"),
            fg_color=ENTRY_BG, border_color=BORDER_LIGHT, border_width=1,
            text_color=FG_PRIMARY, placeholder_text_color=FG_DIM,
            font=_ui(14), height=52, corner_radius=12, width=420)
        self._user_entry.pack(anchor="w")
        self._user_entry.focus()

        # Password
        ctk.CTkLabel(self._form, text=tr("PASSWORD"),
                     font=_ui(10, bold=True),
                     text_color=FG_LABEL, anchor="w"
                     ).pack(anchor="w", pady=(24, 7))
        pw_wrap = ctk.CTkFrame(self._form, fg_color="transparent")
        pw_wrap.pack(anchor="w")
        self._pass_entry = ctk.CTkEntry(
            pw_wrap,
            placeholder_text=tr("Enter password"), show="●",
            fg_color=ENTRY_BG, border_color=BORDER_LIGHT, border_width=1,
            text_color=FG_PRIMARY, placeholder_text_color=FG_DIM,
            font=_ui(14), height=52, corner_radius=12, width=364)
        self._pass_entry.pack(side="left")
        self._show_pw = False
        self._eye_btn = ctk.CTkButton(
            pw_wrap, text="👁", width=50, height=52,
            fg_color=GLASS, hover_color=BORDER_LIGHT,
            text_color=FG_MUTED, font=ctk.CTkFont(size=17),
            command=self._toggle_password, corner_radius=12)
        self._eye_btn.pack(side="left", padx=(6, 0))

        # Status
        self._status_lbl = ctk.CTkLabel(
            self._form, text="",
            font=_ui(12), text_color=FG_ERROR,
            wraplength=420, anchor="w")
        self._status_lbl.pack(anchor="w", pady=(14, 0))

        # Login button
        self._login_btn = ctk.CTkButton(
            self._form, text=tr("LOGIN"),
            font=_mono(15, bold=True),
            fg_color=ACCENT, hover_color=ACCENT_HV,
            text_color="#ffffff",
            height=56, corner_radius=14, width=420,
            command=self._attempt_login)
        self._login_btn.pack(pady=(22, 0))



    # ── Helpers ────────────────────────────────────────────────────────────────

    def _toggle_password(self):
        self._show_pw = not self._show_pw
        self._pass_entry.configure(show="" if self._show_pw else "●")
        self._eye_btn.configure(
            text="🙈" if self._show_pw else "👁",
            text_color=ACCENT if self._show_pw else FG_MUTED)

    def _set_status(self, msg: str, color: str = FG_ERROR):
        self._status_lbl.configure(text=msg, text_color=color)

    def _set_loading(self, loading: bool):
        state = "disabled" if loading else "normal"
        self._login_btn.configure(
            state=state,
            text=tr("Authenticating") if loading else tr("LOGIN"))
        self._user_entry.configure(state=state)
        self._pass_entry.configure(state=state)

    # ── Shake ──────────────────────────────────────────────────────────────────

    def _shake(self):
        self._shake_count = 0
        self._do_shake()

    def _do_shake(self):
        if self._shake_count >= self.SHAKE_STEPS * 2:
            self._form.grid(row=0, column=0)
            return
        d = 1 if self._shake_count % 2 == 0 else -1
        self._form.place(relx=0.5, rely=0.5, anchor="center",
                         x=d * self.SHAKE_DIST)
        self._shake_count += 1
        self.after(self.SHAKE_DELAY, self._do_shake_end)

    def _do_shake_end(self):
        self._form.place(relx=0.5, rely=0.5, anchor="center", x=0)
        self._shake_count += 1
        self.after(self.SHAKE_DELAY, self._do_shake)

    # ── Auth ───────────────────────────────────────────────────────────────────

    def _attempt_login(self):
        username = self._user_entry.get().strip()
        password = self._pass_entry.get()
        if not username:
            self._set_status(tr("err_username_empty"))
            self._user_entry.focus()
            self._shake()
            return
        if not password:
            self._set_status(tr("err_password_empty"))
            self._pass_entry.focus()
            self._shake()
            return
        self._set_loading(True)
        self._set_status("")
        self.after(0, lambda: self._verify(username, password))

    def _verify(self, username: str, password: str):
        try:
            role = self._db.verify_login(username, password)
        except Exception as exc:
            self._set_loading(False)
            self._set_status(tr("err_db") + str(exc))
            self._shake()
            return
        self._set_loading(False)
        if role is None:
            self._set_status(tr("err_invalid_credentials"))
            self._pass_entry.delete(0, "end")
            self._shake()
        else:
            self._set_status(tr("welcome") + username + "!", color=FG_SUCCESS)
            self.after(500, lambda: self._handoff(role))

    def _handoff(self, role: str):
        self.destroy()
        self._on_success(role)