"""
main.py
────────────────────────────────────────────────────────────────────────────
Application entry-point.  Intentionally minimal:
  1. Create the root CTk window
  2. Apply global theme settings
  3. Hand everything to AppController → start()

All navigation logic (login → dashboard → logout cycle) lives in
controllers/app_controller.py
────────────────────────────────────────────────────────────────────────────
"""

import customtkinter as ctk
from controllers.app_controller import AppController


def main():
    # ── Global theme ──────────────────────────────────────────────────────
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    # ── Root window ───────────────────────────────────────────────────────
    root = ctk.CTk()
    root.title("Clothing Commercial Manager v2.0")
    # Uncomment if you have an icon:
    # root.iconbitmap("assets/icon.ico")

    # ── Controller boots the whole app ────────────────────────────────────
    controller = AppController(root, db_path="data/shop_manager.db")
    controller.start()

    # ── Event loop ────────────────────────────────────────────────────────
    root.mainloop()


if __name__ == "__main__":
    main()