"""
models/database.py
────────────────────────────────────────────────────────────────────────────
DatabaseManager — The Model layer (pure data / business logic, zero UI).
────────────────────────────────────────────────────────────────────────────
"""

import sqlite3
import os
import bcrypt


class DatabaseManager:
    def __init__(self, db_path: str = "data/shop_manager.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        
        # Ensure foreign keys are enabled in SQLite
        self.cursor.execute("PRAGMA foreign_keys = ON")
        
        self._run_migrations()
        self._create_tables()
        self._seed_default_admin()
        self._purge_old_sales()   # rolling 30-day window

    # ─── Schema Management ───────────────────────────────────────────────────

    def _run_migrations(self):
        """Non-destructive column additions for pre-existing databases."""
        migrations = [
            ("products", "price",   "REAL DEFAULT 0.0"),
            ("products", "barcode", "TEXT UNIQUE"),
        ]
        for table, column, definition in migrations:
            try:
                self.cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
            except sqlite3.OperationalError:
                pass  # column already exists
        self.conn.commit()

    def _create_tables(self):
        """Initialize the database schema."""
        # Products table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                category    TEXT    NOT NULL,
                price       REAL    DEFAULT 0.0,
                barcode     TEXT    UNIQUE,
                image_path  TEXT
            )
        """)

        # Users table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT    NOT NULL UNIQUE,
                password TEXT    NOT NULL,
                role     TEXT    NOT NULL DEFAULT 'employee'
            )
        """)

        # Variations table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS variations (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER,
                size       TEXT,
                color      TEXT,
                quantity   INTEGER DEFAULT 0,
                FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
            )
        """)

        # Sales log
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                variation_id  INTEGER,
                quantity_sold INTEGER,
                total_price   REAL,
                sale_date     DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (variation_id) REFERENCES variations (id) ON DELETE SET NULL
            )
        """)

        # App settings (key-value store)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL DEFAULT ''
            )
        """)
        self.conn.commit()

        # Seed default settings on first run
        defaults = [
            ("shop_name",        "Zouaoui Shop"),
            ("currency",         "DA"),
            ("low_stock_threshold", "5"),
            ("language",         "en"),
            ("history_days",     "30"),
            ("appearance",       "dark"),
        ]
        for k, v in defaults:
            self.cursor.execute("""
                INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)
            """, (k, v))
        self.conn.commit()

    def _seed_default_admin(self):
        """Creates a default admin account if the users table is empty."""
        self.cursor.execute("SELECT COUNT(*) FROM users")
        if self.cursor.fetchone()[0] == 0:
            hashed_pw = bcrypt.hashpw("admin123".encode("utf-8"), bcrypt.gensalt())
            self.cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                ("admin", hashed_pw, "admin"),
            )
            self.conn.commit()

    # ─── Settings ────────────────────────────────────────────────────────────────

    def get_setting(self, key: str, default: str = "") -> str:
        """Read a single setting value. Returns default if not found."""
        try:
            self.cursor.execute(
                "SELECT value FROM settings WHERE key=?", (key,))
            row = self.cursor.fetchone()
            return row[0] if row else default
        except Exception:
            return default

    def set_setting(self, key: str, value: str):
        """Upsert a setting key/value pair."""
        self.cursor.execute("""
            INSERT INTO settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value
        """, (key, value))
        self.conn.commit()

    def get_all_settings(self) -> dict:
        """Returns all settings as a plain dict."""
        try:
            self.cursor.execute("SELECT key, value FROM settings")
            return {r[0]: r[1] for r in self.cursor.fetchall()}
        except Exception:
            return {}

    def change_password(self, username: str, old_password: str,
                        new_password: str) -> bool:
        """
        Verifies old_password then updates to new_password.
        Returns True on success, False if old password is wrong.
        """
        role = self.verify_login(username, old_password)
        if role is None:
            return False
        self.cursor.execute(
            "SELECT id FROM users WHERE username=?", (username,))
        row = self.cursor.fetchone()
        if not row:
            return False
        hashed = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt())
        self.cursor.execute(
            "UPDATE users SET password=? WHERE id=?", (hashed, row[0]))
        self.conn.commit()
        return True

    def backup_database(self, dest_path: str):
        """Creates a full copy of the database file to dest_path."""
        import shutil
        self.conn.commit()   # flush any pending writes first
        shutil.copy2(self.db_path, dest_path)

    # ─── Restock ─────────────────────────────────────────────────────────────────

    def restock_variation(self, variation_id: int, qty_to_add: int) -> int:
        """
        Adds qty_to_add to the variation's current stock.
        Returns the new total quantity.
        """
        if qty_to_add <= 0:
            raise ValueError("Quantity to add must be greater than 0.")
        self.cursor.execute(
            "UPDATE variations SET quantity = quantity + ? WHERE id = ?",
            (qty_to_add, variation_id))
        self.conn.commit()
        self.cursor.execute(
            "SELECT quantity FROM variations WHERE id = ?", (variation_id,))
        row = self.cursor.fetchone()
        return row[0] if row else 0

    def restock_all_variations(self, product_id: int,
                               entries: list) -> None:
        """
        Bulk restock for a product.
        entries: list of (variation_id, qty_to_add) tuples.
        Runs as a single transaction.
        """
        try:
            for var_id, qty in entries:
                if qty > 0:
                    self.cursor.execute(
                        "UPDATE variations "
                        "SET quantity = quantity + ? WHERE id = ?",
                        (qty, var_id))
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    # ─── Employee / User Management ────────────────────────────────────────────

    def get_all_users(self) -> list:
        """Returns list of dicts {id, username, role} — no passwords."""
        self.cursor.execute(
            "SELECT id, username, role FROM users ORDER BY role, username")
        return [{"id": r[0], "username": r[1], "role": r[2]}
                for r in self.cursor.fetchall()]

    def add_user(self, username: str, password: str, role: str = "employee"):
        """Create a new user. Raises sqlite3.IntegrityError if username taken."""
        import bcrypt
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        self.cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, hashed, role))
        self.conn.commit()

    def update_user(self, user_id: int, username: str,
                    role: str, new_password: str = None):
        """Update username/role and optionally reset password."""
        import bcrypt
        if new_password:
            hashed = bcrypt.hashpw(new_password.encode("utf-8"),
                                   bcrypt.gensalt())
            self.cursor.execute(
                "UPDATE users SET username=?, role=?, password=? WHERE id=?",
                (username, role, hashed, user_id))
        else:
            self.cursor.execute(
                "UPDATE users SET username=?, role=? WHERE id=?",
                (username, role, user_id))
        self.conn.commit()

    def delete_user(self, user_id: int):
        """Delete a user. Refuses to delete the last admin."""
        self.cursor.execute(
            "SELECT COUNT(*) FROM users WHERE role='admin'")
        admin_count = self.cursor.fetchone()[0]
        self.cursor.execute(
            "SELECT role FROM users WHERE id=?", (user_id,))
        row = self.cursor.fetchone()
        if not row:
            raise ValueError("User not found.")
        if row[0] == "admin" and admin_count <= 1:
            raise ValueError("Cannot delete the last admin account.")
        self.cursor.execute("DELETE FROM users WHERE id=?", (user_id,))
        self.conn.commit()

    # ─── Auto-cleanup ────────────────────────────────────────────────────────

    def _purge_old_sales(self, keep_days: int = 30):
        """
        Delete all sales records older than `keep_days` days.
        Called automatically on every startup — keeps the DB lean and ensures
        the history never grows beyond a rolling 30-day window.
        """
        self.cursor.execute("""
            DELETE FROM sales
            WHERE sale_date < datetime('now', ? || ' days')
        """, (f"-{keep_days}",))
        deleted = self.cursor.rowcount
        self.conn.commit()
        return deleted   # useful for logging / tests

    # ─── Authentication ──────────────────────────────────────────────────────

    def verify_login(self, username: str, password: str):
        """Returns the role ('admin'/'employee') if valid, else None."""
        self.cursor.execute("SELECT password, role FROM users WHERE username = ?", (username,))
        row = self.cursor.fetchone()
        if row:
            stored_hash, role = row
            if isinstance(stored_hash, str):
                stored_hash = stored_hash.encode("utf-8")
            if bcrypt.checkpw(password.encode("utf-8"), stored_hash):
                return role
        return None

    # ─── Product CRUD ────────────────────────────────────────────────────────

    def add_product(self, name: str, category: str, price: float, 
                    barcode: str = None, image_path: str = None, variations: list = None):
        """
        Inserts a product and its variations as a single transaction.
        variations: list of (size, color, quantity) tuples.
        """
        try:
            img = image_path or "assets/placeholder.png"
            self.cursor.execute(
                "INSERT INTO products (name, category, price, barcode, image_path) VALUES (?, ?, ?, ?, ?)",
                (name, category, price, barcode, img)
            )
            product_id = self.cursor.lastrowid

            if variations:
                for size, color, qty in variations:
                    self.cursor.execute(
                        "INSERT INTO variations (product_id, size, color, quantity) VALUES (?, ?, ?, ?)",
                        (product_id, size, color, qty)
                    )
            
            self.conn.commit()
            return product_id
        except sqlite3.Error as e:
            self.conn.rollback()
            raise e

    def get_all_products(self) -> list:
        """Returns ALL products (used internally / for exports). 
        Prefer get_products_page() for UI display."""
        self.cursor.execute("""
            SELECT p.id, p.name, p.category, p.price, p.barcode, p.image_path,
                   COALESCE(SUM(v.quantity), 0) AS total_qty
            FROM products p
            LEFT JOIN variations v ON v.product_id = p.id
            GROUP BY p.id
            ORDER BY p.category, p.name
        """)
        return self.cursor.fetchall()

    def count_products(self, search: str = "") -> int:
        """Returns total number of products matching the search term."""
        like = f"%{search}%"
        self.cursor.execute("""
            SELECT COUNT(DISTINCT p.id)
            FROM products p
            WHERE p.name LIKE ? OR p.category LIKE ?
        """, (like, like))
        return self.cursor.fetchone()[0] or 0

    def get_products_page(self, page: int = 0, page_size: int = 20,
                          search: str = "") -> list:
        """
        Returns one page of products with their variations.

        Parameters
        ----------
        page      : 0-based page index
        page_size : number of products per page
        search    : filter applied to name and category

        Returns
        -------
        List of dicts:
            {id, name, category, price, barcode, image_path, variations}
            variations → list of {id, size, color, quantity}
        """
        like   = f"%{search}%"
        offset = page * page_size

        # Step 1: get the IDs for this page only
        self.cursor.execute("""
            SELECT DISTINCT p.id
            FROM products p
            WHERE p.name LIKE ? OR p.category LIKE ?
            ORDER BY p.category, p.name
            LIMIT ? OFFSET ?
        """, (like, like, page_size, offset))
        ids = [r[0] for r in self.cursor.fetchall()]

        if not ids:
            return []

        # Step 2: fetch full data for those IDs only
        placeholders = ",".join("?" * len(ids))
        self.cursor.execute(f"""
            SELECT p.id, p.name, p.category, p.image_path, p.price, p.barcode,
                   v.id, v.size, v.color, v.quantity
            FROM   products p
            LEFT JOIN variations v ON v.product_id = p.id
            WHERE  p.id IN ({placeholders})
            ORDER BY p.category, p.name
        """, ids)

        products: dict = {}
        for r in self.cursor.fetchall():
            pid = r[0]
            if pid not in products:
                products[pid] = {
                    "id": pid, "name": r[1], "category": r[2],
                    "image_path": r[3], "price": r[4], "barcode": r[5],
                    "variations": []
                }
            if r[6] is not None:
                products[pid]["variations"].append(
                    {"id": r[6], "size": r[7],
                     "color": r[8], "quantity": r[9]}
                )

        # Preserve the ORDER BY p.category, p.name order from step 1
        return [products[pid] for pid in ids if pid in products]

    # ─── POS & Sales ─────────────────────────────────────────────────────────

    def sell_by_barcode(self, barcode_value: str):
        """Decrements stock for the first available variation of a barcode."""
        self.cursor.execute("""
            SELECT v.id, v.quantity, p.price, p.name
            FROM variations v
            JOIN products p ON v.product_id = p.id
            WHERE p.barcode = ? AND v.quantity > 0
            LIMIT 1
        """, (barcode_value,))
        
        item = self.cursor.fetchone()
        if not item:
            return False, "المنتج غير موجود أو المخزون نفذ"

        var_id, _, price, p_name = item
        return self.sell_by_variation_id(var_id, price, p_name)

    def sell_by_variation_id(self, variation_id: int, price: float, name_hint: str = "المنتج"):
        """Core logic to process a sale for a specific variation ID."""
        try:
            # Check stock one last time
            self.cursor.execute("SELECT quantity FROM variations WHERE id = ?", (variation_id,))
            row = self.cursor.fetchone()
            if not row or row[0] <= 0:
                return False, "المخزون غير كافي"

            # Execute Update and Log
            self.cursor.execute("UPDATE variations SET quantity = quantity - 1 WHERE id = ?", (variation_id,))
            self.cursor.execute(
                "INSERT INTO sales (variation_id, quantity_sold, total_price) VALUES (?, 1, ?)",
                (variation_id, price)
            )
            self.conn.commit()
            return True, f"تم بيع {name_hint} بنجاح"
        except Exception as exc:
            self.conn.rollback()
            return False, f"خطأ: {exc}"

    def get_first_variation_id(self, product_id: int):
        """Useful for selling via UI click when barcode is unknown."""
        self.cursor.execute(
            "SELECT id FROM variations WHERE product_id = ? AND quantity > 0 LIMIT 1",
            (product_id,)
        )
        row = self.cursor.fetchone()
        return row[0] if row else None

    # ─── Metrics & Cleanup ───────────────────────────────────────────────────

    def get_dashboard_metrics(self):
        """Returns dict with all home-page metrics."""
        # Total stock value
        self.cursor.execute(
            "SELECT COALESCE(SUM(p.price * v.quantity), 0) "
            "FROM products p JOIN variations v ON p.id = v.product_id")
        total_value = self.cursor.fetchone()[0] or 0.0

        # Today revenue
        self.cursor.execute(
            "SELECT COALESCE(SUM(total_price), 0) FROM sales "
            "WHERE date(sale_date) = date('now')")
        today_revenue = self.cursor.fetchone()[0] or 0.0

        # Low stock threshold from settings
        threshold = int(self.get_setting("low_stock_threshold", "5"))
        self.cursor.execute(
            "SELECT COUNT(*) FROM variations WHERE quantity > 0 AND quantity <= ?",
            (threshold,))
        low_stock_count = self.cursor.fetchone()[0] or 0

        # Total products
        self.cursor.execute("SELECT COUNT(*) FROM products")
        total_products = self.cursor.fetchone()[0] or 0

        # Today sales count
        self.cursor.execute(
            "SELECT COALESCE(SUM(quantity_sold), 0) FROM sales "
            "WHERE date(sale_date) = date('now')")
        today_units = self.cursor.fetchone()[0] or 0

        # Recent 8 sales
        self.cursor.execute("""
            SELECT s.sale_date, p.name, v.size, v.color,
                   s.quantity_sold, s.total_price
            FROM sales s
            LEFT JOIN variations v ON s.variation_id = v.id
            LEFT JOIN products   p ON v.product_id   = p.id
            ORDER BY s.sale_date DESC
            LIMIT 8
        """)
        recent_sales = [
            {"date": r[0], "name": r[1] or "—", "size": r[2] or "—",
             "color": r[3] or "—", "qty": r[4], "total": r[5] or 0}
            for r in self.cursor.fetchall()
        ]

        # Low stock items list
        self.cursor.execute("""
            SELECT p.name, v.size, v.color, v.quantity
            FROM variations v
            JOIN products p ON v.product_id = p.id
            WHERE v.quantity > 0 AND v.quantity <= ?
            ORDER BY v.quantity ASC
            LIMIT 10
        """, (threshold,))
        low_stock_items = [
            {"name": r[0], "size": r[1] or "—",
             "color": r[2] or "—", "qty": r[3]}
            for r in self.cursor.fetchall()
        ]

        return {
            "total_value":    total_value,
            "today_revenue":  today_revenue,
            "low_stock_count": low_stock_count,
            "total_products": total_products,
            "today_units":    today_units,
            "recent_sales":   recent_sales,
            "low_stock_items": low_stock_items,
        }

    # ─── Sales History ──────────────────────────────────────────────────────

    def get_sales_history(self, days: int = 15, search: str = "",
                          page: int = 0, page_size: int = 40) -> list:
        """
        Returns paginated sales rows for the last `days` days.

        Each row dict:
            sale_id, sale_date, product_name, category,
            size, color, quantity_sold, total_price
        """
        like = f"%{search}%"
        offset = page * page_size
        self.cursor.execute("""
            SELECT
                s.id,
                s.sale_date,
                p.name        AS product_name,
                p.category,
                v.size,
                v.color,
                s.quantity_sold,
                s.total_price
            FROM sales s
            LEFT JOIN variations v ON s.variation_id = v.id
            LEFT JOIN products   p ON v.product_id   = p.id
            WHERE s.sale_date >= datetime('now', ? || ' days')
              AND (p.name     LIKE ? OR
                   p.category LIKE ? OR
                   v.size     LIKE ? OR
                   v.color    LIKE ?)
            ORDER BY s.sale_date DESC
            LIMIT ? OFFSET ?
        """, (f"-{days}", like, like, like, like, page_size, offset))
        cols = ["sale_id", "sale_date", "product_name", "category",
                "size", "color", "quantity_sold", "total_price"]
        return [dict(zip(cols, r)) for r in self.cursor.fetchall()]

    def count_sales_history(self, days: int = 15, search: str = "") -> int:
        """Total number of sale rows matching the filters."""
        like = f"%{search}%"
        self.cursor.execute("""
            SELECT COUNT(*)
            FROM sales s
            LEFT JOIN variations v ON s.variation_id = v.id
            LEFT JOIN products   p ON v.product_id   = p.id
            WHERE s.sale_date >= datetime('now', ? || ' days')
              AND (p.name     LIKE ? OR
                   p.category LIKE ? OR
                   v.size     LIKE ? OR
                   v.color    LIKE ?)
        """, (f"-{days}", like, like, like, like))
        return self.cursor.fetchone()[0] or 0

    def get_sales_summary(self, days: int = 15) -> dict:
        """
        Returns summary stats for the period:
            total_revenue, total_units, best_seller (name),
            daily_revenue  →  list of (date_str, revenue) ordered ASC
        """
        self.cursor.execute("""
            SELECT
                COALESCE(SUM(s.total_price),   0) AS revenue,
                COALESCE(SUM(s.quantity_sold), 0) AS units
            FROM sales s
            WHERE s.sale_date >= datetime('now', ? || ' days')
        """, (f"-{days}",))
        rev, units = self.cursor.fetchone()

        # Best seller
        self.cursor.execute("""
            SELECT p.name, SUM(s.quantity_sold) AS qty
            FROM sales s
            LEFT JOIN variations v ON s.variation_id = v.id
            LEFT JOIN products   p ON v.product_id   = p.id
            WHERE s.sale_date >= datetime('now', ? || ' days')
            GROUP BY p.id
            ORDER BY qty DESC
            LIMIT 1
        """, (f"-{days}",))
        row = self.cursor.fetchone()
        best = row[0] if row else "—"

        # Daily revenue for the sparkline
        self.cursor.execute("""
            SELECT date(s.sale_date) AS day,
                   SUM(s.total_price) AS daily_rev
            FROM sales s
            WHERE s.sale_date >= datetime('now', ? || ' days')
            GROUP BY day
            ORDER BY day ASC
        """, (f"-{days}",))
        daily = [(r[0], r[1] or 0.0) for r in self.cursor.fetchall()]

        return {"total_revenue": rev, "total_units": units,
                "best_seller": best, "daily_revenue": daily}

    def close(self):
        """Properly close the connection."""
        self.conn.close()