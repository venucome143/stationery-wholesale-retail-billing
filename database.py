import sqlite3
from datetime import datetime


class DatabaseManager:
    """Handles SQLite connection, normalized schema, and safe parameterized CRUD."""

    def __init__(self, db_name="stationery_store.db"):
        self.db_name = db_name
        self.create_tables()
        self.seed_sample_data()

    def _connect(self):
        """Creates a database connection with Foreign Key enforcement enabled."""
        conn = sqlite3.connect(self.db_name)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def create_tables(self):
        """Creates normalized items, customers, and invoices tables."""
        conn = self._connect()
        try:
            cur = conn.cursor()

            # 1. Items Table (Allows default or custom user-typed categories)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    wholesale_price REAL NOT NULL CHECK(wholesale_price >= 0),
                    retail_price REAL NOT NULL CHECK(retail_price >= 0),
                    stock_units INTEGER NOT NULL CHECK(stock_units >= 0)
                )
            """)

            # Auto-upgrade existing DB table if it still has the old 3-category CHECK rule
            self._migrate_remove_category_check(conn)

            # 2. Customers Table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS customers (
                    cust_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    phone TEXT UNIQUE NOT NULL,
                    gst_number TEXT
                )
            """)

            # 3. Invoices Table (Linked to Customers via Foreign Key)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS invoices (
                    inv_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cust_id INTEGER NOT NULL,
                    inv_date TEXT NOT NULL,
                    subtotal REAL NOT NULL CHECK(subtotal >= 0),
                    discount REAL NOT NULL DEFAULT 0.0 CHECK(discount >= 0),
                    total_amount REAL NOT NULL CHECK(total_amount >= 0),
                    FOREIGN KEY (cust_id) REFERENCES customers(cust_id) ON DELETE RESTRICT
                )
            """)

            conn.commit()
        finally:
            conn.close()

    def _migrate_remove_category_check(self, conn):
        """Removes the old 3-category CHECK constraint without losing existing records."""
        cur = conn.cursor()
        cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='items'")
        row = cur.fetchone()
        if row and row[0] and "CHECK(category IN" in row[0]:
            cur.execute("ALTER TABLE items RENAME TO items_old")
            cur.execute("""
                CREATE TABLE items (
                    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    wholesale_price REAL NOT NULL CHECK(wholesale_price >= 0),
                    retail_price REAL NOT NULL CHECK(retail_price >= 0),
                    stock_units INTEGER NOT NULL CHECK(stock_units >= 0)
                )
            """)
            cur.execute("""
                INSERT INTO items (item_id, item_code, name, category, wholesale_price, retail_price, stock_units)
                SELECT item_id, item_code, name, category, wholesale_price, retail_price, stock_units
                FROM items_old
            """)
            cur.execute("DROP TABLE items_old")
            conn.commit()

    def seed_sample_data(self):
        """Inserts starter records only when tables are empty for immediate testing."""
        conn = self._connect()
        try:
            cur = conn.cursor()

            cur.execute("SELECT COUNT(*) FROM items")
            if cur.fetchone()[0] == 0:
                sample_items = [
                    ("PAP-001", "A4 Copier Paper (500 Sheets)", "Paper", 240.0, 290.0, 120),
                    ("WRT-001", "Blue Gel Pen Pack (10 pcs)", "Writing", 75.0, 100.0, 85),
                    ("DSK-001", "Heavy Duty Stapler", "Desk Supplies", 130.0, 175.0, 40),
                ]
                cur.executemany("""
                    INSERT INTO items (item_code, name, category, wholesale_price, retail_price, stock_units)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, sample_items)

            cur.execute("SELECT COUNT(*) FROM customers")
            if cur.fetchone()[0] == 0:
                sample_customers = [
                    ("Walk-In Retail Customer", "9999900001", ""),
                    ("Vidya Book Depot (Wholesale)", "9845012345", "29ABCDE1234F1Z5"),
                ]
                cur.executemany("""
                    INSERT INTO customers (name, phone, gst_number)
                    VALUES (?, ?, ?)
                """, sample_customers)

            conn.commit()
        finally:
            conn.close()

    # -------------------- ITEMS CRUD --------------------

    def fetch_categories(self):
        """Returns the 3 starter categories plus any custom categories added by the user."""
        defaults = ["Paper", "Writing", "Desk Supplies"]
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("SELECT DISTINCT category FROM items WHERE TRIM(category) != '' ORDER BY category")
            db_cats = [row[0] for row in cur.fetchall()]
        finally:
            conn.close()

        combined = list(defaults)
        for cat in db_cats:
            if cat not in combined:
                combined.append(cat)
        return combined

    def add_item(self, item_code, name, category, wholesale_price, retail_price, stock_units):
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO items (item_code, name, category, wholesale_price, retail_price, stock_units)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (item_code, name, category, wholesale_price, retail_price, stock_units))
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise
        finally:
            conn.close()

    def fetch_items(self, search_term="", category_filter="All"):
        conn = self._connect()
        try:
            cur = conn.cursor()
            query = """
                SELECT item_id, item_code, name, category, wholesale_price, retail_price, stock_units
                FROM items
                WHERE (item_code LIKE ? OR name LIKE ?)
            """
            params = [f"%{search_term}%", f"%{search_term}%"]

            if category_filter != "All":
                query += " AND category = ?"
                params.append(category_filter)

            query += " ORDER BY item_id DESC"
            cur.execute(query, tuple(params))
            return cur.fetchall()
        finally:
            conn.close()

    def update_item(self, item_id, item_code, name, category, wholesale_price, retail_price, stock_units):
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("""
                UPDATE items
                SET item_code = ?, name = ?, category = ?, wholesale_price = ?, retail_price = ?, stock_units = ?
                WHERE item_id = ?
            """, (item_code, name, category, wholesale_price, retail_price, stock_units, item_id))
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_item(self, item_id):
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM items WHERE item_id = ?", (item_id,))
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise
        finally:
            conn.close()

    # -------------------- CUSTOMERS CRUD --------------------

    def add_customer(self, name, phone, gst_number):
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO customers (name, phone, gst_number)
                VALUES (?, ?, ?)
            """, (name, phone, gst_number))
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise
        finally:
            conn.close()

    def fetch_customers(self, search_term=""):
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT cust_id, name, phone, gst_number
                FROM customers
                WHERE name LIKE ? OR phone LIKE ? OR IFNULL(gst_number, '') LIKE ?
                ORDER BY cust_id DESC
            """, (f"%{search_term}%", f"%{search_term}%", f"%{search_term}%"))
            return cur.fetchall()
        finally:
            conn.close()

    def update_customer(self, cust_id, name, phone, gst_number):
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("""
                UPDATE customers
                SET name = ?, phone = ?, gst_number = ?
                WHERE cust_id = ?
            """, (name, phone, gst_number, cust_id))
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_customer(self, cust_id):
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM customers WHERE cust_id = ?", (cust_id,))
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise
        finally:
            conn.close()

    # -------------------- INVOICES & TRANSACTIONAL BILLING --------------------

    def create_invoice(self, cust_id, subtotal, discount, total_amount, cart_items):
        """
        Atomically creates an invoice and deducts purchased units from stock.
        Rolls back everything if stock is insufficient or a DB error occurs.
        """
        conn = self._connect()
        try:
            cur = conn.cursor()

            for entry in cart_items:
                cur.execute("SELECT stock_units, name FROM items WHERE item_id = ?", (entry["item_id"],))
                row = cur.fetchone()
                if not row:
                    raise ValueError(f"Item ID {entry['item_id']} no longer exists.")
                current_stock, item_name = row
                if entry["qty"] > current_stock:
                    raise ValueError(
                        f"Insufficient stock for '{item_name}'. Available: {current_stock}, Requested: {entry['qty']}."
                    )

            inv_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute("""
                INSERT INTO invoices (cust_id, inv_date, subtotal, discount, total_amount)
                VALUES (?, ?, ?, ?, ?)
            """, (cust_id, inv_date, subtotal, discount, total_amount))
            inv_id = cur.lastrowid

            for entry in cart_items:
                cur.execute("""
                    UPDATE items
                    SET stock_units = stock_units - ?
                    WHERE item_id = ?
                """, (entry["qty"], entry["item_id"]))

            conn.commit()
            return inv_id, inv_date
        except (sqlite3.Error, ValueError):
            conn.rollback()
            raise
        finally:
            conn.close()

    def fetch_invoices(self):
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT i.inv_id, c.name, i.inv_date, i.subtotal, i.discount, i.total_amount
                FROM invoices i
                JOIN customers c ON i.cust_id = c.cust_id
                ORDER BY i.inv_id DESC
            """)
            return cur.fetchall()
        finally:
            conn.close()