"""
controllers/app_controller.py
────────────────────────────────────────────────────────────────────────────
AppController — the single orchestrator (Controller layer in MVC).

Responsibilities
────────────────
  • Owns the DatabaseManager (Model) and shared sqlite3 connection
  • Decides which View is active: Login → Dashboard → (logout) → Login
  • Wires callbacks so Views never import or reference each other
  • Exposes a minimal public API: start() / logout()

Views and Models are late-imported to keep the module graph clean:
  models/database.py  ← no UI imports
  views/login_window.py ← no controller imports
  views/dashboard_view.py ← no controller imports

Usage in main.py
────────────────
    controller = AppController(root, db_path="data/shop_manager.db")
    controller.start()
────────────────────────────────────────────────────────────────────────────
"""

import sqlite3
import customtkinter as ctk

from models.database import DatabaseManager


class AppController:
    """
    Parameters
    ----------
    root    : ctk.CTk — root window created in main.py
    db_path : str     — path to the SQLite database file
    """

    LOGIN_SIZE     = "1280x820"
    DASHBOARD_SIZE = "1280x820"

    def __init__(self, root: ctk.CTk, db_path: str = "data/shop_manager.db"):
        self.root       = root
        self.db_path    = db_path
        self.db_manager = DatabaseManager(db_path=db_path)
        # Keep a direct connection for widgets that still accept raw sqlite3
        self.db_conn    = self.db_manager.conn
        self.role: str  = ""

        # Restore saved language and appearance BEFORE any view is built
        from translations import set_language
        saved_lang = self.db_manager.get_setting("language", "en")
        set_language(saved_lang)

        import customtkinter as _ctk
        saved_mode = self.db_manager.get_setting("appearance", "dark")
        _ctk.set_appearance_mode(saved_mode)

        # Late imports — views stay decoupled at module level
        from views.login_window   import LoginWindow
        from views.dashboard import DashboardView
        self._LoginWindow    = LoginWindow
        self._DashboardView  = DashboardView

    # ─── Public API ───────────────────────────────────────────────────────

    def start(self):
        """Entry-point: show the login screen and start the event loop."""
        self._resize(self.LOGIN_SIZE, resizable=False)
        self._mount_login()

    def logout(self):
        """Tear down the dashboard and return to the login screen."""
        self._clear_root()
        self._resize(self.LOGIN_SIZE, resizable=False)
        self._mount_login()

    # ─── View mounting ────────────────────────────────────────────────────

    def _mount_login(self):
        # Open login maximized — LoginWindow will also call state("zoomed")
        self.root.state("zoomed")
        view = self._LoginWindow(
            self.root,
            db_manager=self.db_manager,
            on_login_success=self._on_login_success,
        )
        view.pack(fill="both", expand=True)

    def _mount_dashboard(self):
        view = self._DashboardView(
            self.root,
            db_conn=self.db_conn,
            db_manager=self.db_manager,
            role=self.role,
            on_logout=self.logout,
        )
        view.pack(fill="both", expand=True)

    # ─── Callbacks ────────────────────────────────────────────────────────

    def _on_login_success(self, role: str):
        """Called by LoginWindow when credentials are accepted."""
        self.role = role
        self._clear_root()
        self._resize(self.DASHBOARD_SIZE, resizable=True)
        self._mount_dashboard()

    # ─── Helpers ──────────────────────────────────────────────────────────

    def _clear_root(self):
        """Destroy every child widget of the root window."""
        for w in self.root.winfo_children():
            w.destroy()

    def _resize(self, geometry: str, resizable: bool = True):
        """Set window dimensions and centre on screen."""
        w, h = map(int, geometry.split("x"))
        self.root.resizable(resizable, resizable)
        sx = (self.root.winfo_screenwidth()  - w) // 2
        sy = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"{w}x{h}+{sx}+{sy}")
        self.root.update_idletasks()