import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from database import DatabaseManager
from invoice_printer import generate_and_open_invoice

DEFAULT_CATEGORIES = ("Paper", "Writing", "Desk Supplies")

THEMES = {
    "dark": {
        "bg": "#0F172A",
        "surface": "#1E293B",
        "surface_alt": "#263348",
        "header_bg": "#111C33",
        "input_bg": "#0B1220",
        "border": "#334155",
        "fg": "#F8FAFC",
        "muted": "#94A3B8",
        "accent": "#3B82F6",
        "accent_hover": "#2563EB",
        "success": "#10B981",
        "success_hover": "#059669",
        "warning": "#F59E0B",
        "warning_hover": "#D97706",
        "danger": "#EF4444",
        "danger_hover": "#DC2626",
        "secondary": "#334155",
        "secondary_hover": "#475569",
        "select_bg": "#2563EB",
        "select_fg": "#FFFFFF",
        "tab_bg": "#1E293B",
        "tab_active": "#3B82F6",
        "total_fg": "#34D399",
    },
    "light": {
        "bg": "#F1F5F9",
        "surface": "#FFFFFF",
        "surface_alt": "#F8FAFC",
        "header_bg": "#1E293B",
        "input_bg": "#FFFFFF",
        "border": "#CBD5E1",
        "fg": "#0F172A",
        "muted": "#475569",
        "accent": "#2563EB",
        "accent_hover": "#1D4ED8",
        "success": "#059669",
        "success_hover": "#047857",
        "warning": "#D97706",
        "warning_hover": "#B45309",
        "danger": "#DC2626",
        "danger_hover": "#B91C1C",
        "secondary": "#64748B",
        "secondary_hover": "#475569",
        "select_bg": "#2563EB",
        "select_fg": "#FFFFFF",
        "tab_bg": "#E2E8F0",
        "tab_active": "#2563EB",
        "total_fg": "#047857",
    },
}


class StationeryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Stationery Wholesale Inventory & Retail Billing Counter")
        self.root.geometry("1180x720")
        self.root.minsize(1020, 650)

        self.db = DatabaseManager()
        self.current_theme = "dark"
        self.style = ttk.Style()
        self.style.theme_use("clam")

        # State tracking variables
        self.selected_item_id = None
        self.selected_cust_id = None
        self.cart_items = []
        self.customer_map = {}      # Display label -> cust_id
        self.customer_details = {}  # cust_id -> (cust_id, name, phone, gst_number)
        self.item_map = {}          # Display label -> item tuple

        self._build_layout()
        self.apply_theme()

        # Initial load into tables, dropdowns, categories, and KPI cards
        self.refresh_all()

    # =========================================================================
    # STYLING & THEME ENGINE (DARK / LIGHT TOGGLE)
    # =========================================================================

    def apply_theme(self):
        t = THEMES[self.current_theme]
        self.root.configure(bg=t["bg"])

        # Base Frames & Labels
        self.style.configure("TFrame", background=t["bg"])
        self.style.configure("Card.TFrame", background=t["surface"])
        self.style.configure("TLabel", background=t["bg"], foreground=t["fg"], font=("Segoe UI", 9))
        self.style.configure("Card.TLabel", background=t["surface"], foreground=t["fg"], font=("Segoe UI", 9))
        self.style.configure("Muted.TLabel", background=t["surface"], foreground=t["muted"], font=("Segoe UI", 8))
        self.style.configure("Subtotal.TLabel", background=t["surface"], foreground=t["muted"], font=("Segoe UI", 10, "bold"))
        self.style.configure("Total.TLabel", background=t["surface"], foreground=t["total_fg"], font=("Segoe UI", 13, "bold"))

        # LabelFrames (Cards)
        self.style.configure(
            "Section.TLabelframe",
            background=t["surface"],
            bordercolor=t["border"],
            borderwidth=1,
            relief="solid",
        )
        self.style.configure(
            "Section.TLabelframe.Label",
            background=t["surface"],
            foreground=t["accent"],
            font=("Segoe UI", 10, "bold"),
        )

        # Notebook Tabs
        self.style.configure("TNotebook", background=t["bg"], borderwidth=0)
        self.style.configure(
            "TNotebook.Tab",
            background=t["tab_bg"],
            foreground=t["muted"] if self.current_theme == "dark" else "#334155",
            font=("Segoe UI", 10, "bold"),
            padding=(16, 8),
            borderwidth=0,
        )
        self.style.map(
            "TNotebook.Tab",
            background=[("selected", t["tab_active"])],
            foreground=[("selected", "#FFFFFF")],
        )

        # Entries & Comboboxes (including editable Category combobox cursor & text)
        self.style.configure(
            "TEntry",
            fieldbackground=t["input_bg"],
            foreground=t["fg"],
            insertcolor=t["fg"],
            bordercolor=t["border"],
            lightcolor=t["accent"],
            darkcolor=t["border"],
            padding=5,
        )
        self.style.configure(
            "TCombobox",
            fieldbackground=t["input_bg"],
            background=t["surface"],
            foreground=t["fg"],
            insertcolor=t["fg"],
            arrowcolor=t["fg"],
            bordercolor=t["border"],
            padding=5,
        )
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", t["input_bg"]), ("!readonly", t["input_bg"])],
            foreground=[("readonly", t["fg"]), ("!readonly", t["fg"])],
            selectbackground=[("readonly", t["input_bg"]), ("!readonly", t["select_bg"])],
            selectforeground=[("readonly", t["fg"]), ("!readonly", t["select_fg"])],
        )
        self.root.option_add("*TCombobox*Listbox.background", t["input_bg"])
        self.root.option_add("*TCombobox*Listbox.foreground", t["fg"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", t["select_bg"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", t["select_fg"])

        # Color-Coded Action Buttons
        button_specs = [
            ("Primary.TButton", t["accent"], t["accent_hover"]),
            ("Success.TButton", t["success"], t["success_hover"]),
            ("Warning.TButton", t["warning"], t["warning_hover"]),
            ("Danger.TButton", t["danger"], t["danger_hover"]),
            ("Secondary.TButton", t["secondary"], t["secondary_hover"]),
        ]
        for style_name, bg_col, hover_col in button_specs:
            self.style.configure(
                style_name,
                background=bg_col,
                foreground="#FFFFFF",
                font=("Segoe UI", 9, "bold"),
                padding=(12, 6),
                borderwidth=0,
                focusthickness=0,
            )
            self.style.map(
                style_name,
                background=[("active", hover_col), ("pressed", hover_col)],
                foreground=[("active", "#FFFFFF")],
            )

        # Treeview Tables
        self.style.configure(
            "Treeview",
            background=t["surface"],
            fieldbackground=t["surface"],
            foreground=t["fg"],
            rowheight=28,
            bordercolor=t["border"],
            borderwidth=0,
            font=("Segoe UI", 9),
        )
        self.style.configure(
            "Treeview.Heading",
            background=t["header_bg"] if self.current_theme == "dark" else "#E2E8F0",
            foreground="#F8FAFC" if self.current_theme == "dark" else "#0F172A",
            font=("Segoe UI", 9, "bold"),
            padding=(6, 7),
            relief="flat",
        )
        self.style.map(
            "Treeview",
            background=[("selected", t["select_bg"])],
            foreground=[("selected", t["select_fg"])],
        )

        # Scrollbar
        self.style.configure(
            "Vertical.TScrollbar",
            background=t["surface_alt"],
            troughcolor=t["bg"],
            bordercolor=t["bg"],
            arrowcolor=t["muted"],
        )

        # Update Header Banner
        self.header_bar.configure(bg=t["header_bg"])
        self.title_box.configure(bg=t["header_bg"])
        self.title_lbl.configure(bg=t["header_bg"], fg="#F8FAFC")
        self.subtitle_lbl.configure(bg=t["header_bg"], fg="#94A3B8")
        self.header_right.configure(bg=t["header_bg"])
        self.theme_btn.configure(
            text="Switch to Light Mode" if self.current_theme == "dark" else "Switch to Dark Mode"
        )

        # Update KPI Cards
        for card, title_lbl, val_lbl, accent_col in self.kpi_cards:
            card.configure(bg=t["surface"], highlightbackground=t["border"])
            title_lbl.configure(bg=t["surface"], fg=t["muted"])
            val_lbl.configure(bg=t["surface"], fg=accent_col)

        # Update tk.Spinbox controls
        for sb in (self.stock_spinbox, self.qty_spinbox):
            sb.configure(
                bg=t["input_bg"],
                fg=t["fg"],
                insertbackground=t["fg"],
                buttonbackground=t["surface_alt"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=t["border"],
                highlightcolor=t["accent"],
                font=("Segoe UI", 9),
            )

        # Zebra-stripe colors for all 4 Treeview tables
        for tree in (self.inv_tree, self.cust_tree, self.cart_tree, self.invoices_tree):
            tree.tag_configure("even", background=t["surface"])
            tree.tag_configure("odd", background=t["surface_alt"])

    def toggle_theme(self):
        self.current_theme = "light" if self.current_theme == "dark" else "dark"
        self.apply_theme()

    # =========================================================================
    # MAIN WINDOW LAYOUT (BANNER + KPI STRIP + NOTEBOOK TABS)
    # =========================================================================

    def _build_layout(self):
        # Top Header Banner
        self.header_bar = tk.Frame(self.root, padx=18, pady=12)
        self.header_bar.pack(fill="x")

        self.title_box = tk.Frame(self.header_bar)
        self.title_box.pack(side="left")

        self.title_lbl = tk.Label(
            self.title_box,
            text="Stationery Wholesale Inventory & Retail Billing Counter",
            font=("Segoe UI", 15, "bold"),
        )
        self.title_lbl.pack(anchor="w")

        self.subtitle_lbl = tk.Label(
            self.title_box,
            text="Paper  •  Writing  •  Desk Supplies  •  Custom Categories   |   SQLite3 Live POS",
            font=("Segoe UI", 9),
        )
        self.subtitle_lbl.pack(anchor="w")

        self.header_right = tk.Frame(self.header_bar)
        self.header_right.pack(side="right")

        self.theme_btn = ttk.Button(
            self.header_right,
            text="Switch to Light Mode",
            style="Secondary.TButton",
            command=self.toggle_theme,
        )
        self.theme_btn.pack(side="right")

        # Live KPI Summary Strip
        kpi_container = ttk.Frame(self.root, padding=(14, 10, 14, 4))
        kpi_container.pack(fill="x")

        self.kpi_cards = []
        self.kpi_values = {}
        kpi_specs = [
            ("items", "INVENTORY ITEMS", "0", "#3B82F6"),
            ("stock", "TOTAL STOCK UNITS", "0", "#10B981"),
            ("customers", "REGISTERED CUSTOMERS", "0", "#F59E0B"),
            ("revenue", "TOTAL BILLED SALES", "Rs. 0.00", "#A855F7"),
        ]
        for idx, (key, label, default_val, accent_col) in enumerate(kpi_specs):
            card = tk.Frame(kpi_container, highlightthickness=1, padx=14, pady=8)
            card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 8, 0))
            kpi_container.columnconfigure(idx, weight=1)

            t_lbl = tk.Label(card, text=label, font=("Segoe UI", 8, "bold"))
            t_lbl.pack(anchor="w")
            v_lbl = tk.Label(card, text=default_val, font=("Segoe UI", 14, "bold"))
            v_lbl.pack(anchor="w", pady=(2, 0))

            self.kpi_cards.append((card, t_lbl, v_lbl, accent_col))
            self.kpi_values[key] = v_lbl

        # Tabbed Workspace
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=14, pady=(6, 12))

        self.inventory_tab = ttk.Frame(self.notebook, padding=10)
        self.customers_tab = ttk.Frame(self.notebook, padding=10)
        self.billing_tab = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.inventory_tab, text="  1. Inventory Management  ")
        self.notebook.add(self.customers_tab, text="  2. Customers  ")
        self.notebook.add(self.billing_tab, text="  3. Billing Counter  ")

        self._build_inventory_tab()
        self._build_customers_tab()
        self._build_billing_tab()

    def refresh_all(self):
        self.refresh_categories()
        self.refresh_inventory_table()
        self.refresh_customers_table()
        self.refresh_billing_dropdowns()
        self.refresh_invoices_table()
        self.refresh_kpis()

    def refresh_categories(self):
        """Syncs both Category dropdowns with starter + user-typed categories from SQLite."""
        categories = self.db.fetch_categories()
        self.category_combo["values"] = categories

        current_filter = self.inv_filter_combo.get()
        filter_values = ["All"] + categories
        self.inv_filter_combo["values"] = filter_values
        if current_filter in filter_values:
            self.inv_filter_combo.set(current_filter)
        else:
            self.inv_filter_combo.current(0)

    def refresh_kpis(self):
        items = self.db.fetch_items()
        customers = self.db.fetch_customers()
        invoices = self.db.fetch_invoices()

        total_stock = sum(row[6] for row in items)
        total_sales = sum(row[5] for row in invoices)

        self.kpi_values["items"].config(text=str(len(items)))
        self.kpi_values["stock"].config(text=f"{total_stock:,}")
        self.kpi_values["customers"].config(text=str(len(customers)))
        self.kpi_values["revenue"].config(text=f"Rs. {total_sales:,.2f}")

    # =========================================================================
    # TAB 1: INVENTORY MANAGEMENT (CRUD + SEARCH)
    # =========================================================================

    def _build_inventory_tab(self):
        form_frame = ttk.LabelFrame(
            self.inventory_tab, text="  Item Details (Wholesale & Retail)  ", style="Section.TLabelframe", padding=12
        )
        form_frame.pack(fill="x", pady=(0, 10))

        # Row 0: Item Code, Name, Category (Select OR Type Custom)
        ttk.Label(form_frame, text="Item Code:*", style="Card.TLabel").grid(row=0, column=0, sticky="w", padx=6, pady=6)
        self.item_code_entry = ttk.Entry(form_frame, width=18)
        self.item_code_entry.grid(row=0, column=1, sticky="w", padx=6, pady=6)

        ttk.Label(form_frame, text="Item Name:*", style="Card.TLabel").grid(row=0, column=2, sticky="w", padx=6, pady=6)
        self.item_name_entry = ttk.Entry(form_frame, width=32)
        self.item_name_entry.grid(row=0, column=3, sticky="w", padx=6, pady=6)

        ttk.Label(form_frame, text="Category (Select or Type):*", style="Card.TLabel").grid(row=0, column=4, sticky="w", padx=6, pady=6)
        self.category_combo = ttk.Combobox(form_frame, values=DEFAULT_CATEGORIES, state="normal", width=20)
        self.category_combo.grid(row=0, column=5, sticky="w", padx=6, pady=6)
        self.category_combo.set(DEFAULT_CATEGORIES[0])

        # Row 1: Wholesale Price, Retail Price, Stock Units
        ttk.Label(form_frame, text="Wholesale Price (Rs.):*", style="Card.TLabel").grid(row=1, column=0, sticky="w", padx=6, pady=6)
        self.wholesale_entry = ttk.Entry(form_frame, width=18)
        self.wholesale_entry.grid(row=1, column=1, sticky="w", padx=6, pady=6)

        ttk.Label(form_frame, text="Retail Price (Rs.):*", style="Card.TLabel").grid(row=1, column=2, sticky="w", padx=6, pady=6)
        self.retail_entry = ttk.Entry(form_frame, width=18)
        self.retail_entry.grid(row=1, column=3, sticky="w", padx=6, pady=6)

        ttk.Label(form_frame, text="Stock (Packs/Units):*", style="Card.TLabel").grid(row=1, column=4, sticky="w", padx=6, pady=6)
        self.stock_spinbox = tk.Spinbox(form_frame, from_=0, to=100000, width=20)
        self.stock_spinbox.grid(row=1, column=5, sticky="w", padx=6, pady=6)

        # Action Buttons
        btn_frame = ttk.Frame(form_frame, style="Card.TFrame")
        btn_frame.grid(row=2, column=0, columnspan=6, sticky="w", pady=(10, 2))
        ttk.Button(btn_frame, text="+ Add Item", style="Primary.TButton", command=self.add_item).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Update Selected", style="Warning.TButton", command=self.update_item).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Delete Selected", style="Danger.TButton", command=self.delete_item).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Clear Form", style="Secondary.TButton", command=self.clear_item_form).pack(side="left")

        # Search & Filter Bar
        search_frame = ttk.Frame(self.inventory_tab)
        search_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(search_frame, text="Search (Code / Name):").pack(side="left", padx=(0, 6))
        self.inv_search_entry = ttk.Entry(search_frame, width=30)
        self.inv_search_entry.pack(side="left", padx=(0, 12))
        self.inv_search_entry.bind("<KeyRelease>", lambda _e: self.refresh_inventory_table())

        ttk.Label(search_frame, text="Filter Category:").pack(side="left", padx=(0, 6))
        self.inv_filter_combo = ttk.Combobox(
            search_frame, values=("All",) + DEFAULT_CATEGORIES, state="readonly", width=18
        )
        self.inv_filter_combo.current(0)
        self.inv_filter_combo.pack(side="left", padx=(0, 10))
        self.inv_filter_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_inventory_table())

        ttk.Button(search_frame, text="Reset Filter", style="Secondary.TButton", command=self.reset_inventory_search).pack(side="left")

        # Inventory Treeview Table
        table_frame = ttk.Frame(self.inventory_tab)
        table_frame.pack(fill="both", expand=True)

        cols = ("item_id", "item_code", "name", "category", "wholesale_price", "retail_price", "stock_units")
        self.inv_tree = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")

        headings = {
            "item_id": ("ID", 55),
            "item_code": ("Code", 110),
            "name": ("Item Name", 300),
            "category": ("Category", 140),
            "wholesale_price": ("Wholesale (Rs.)", 130),
            "retail_price": ("Retail (Rs.)", 130),
            "stock_units": ("Stock Units", 110),
        }
        for col, (label, width) in headings.items():
            self.inv_tree.heading(col, text=label)
            anchor = "e" if col in ("wholesale_price", "retail_price", "stock_units") else "w"
            self.inv_tree.column(col, width=width, anchor=anchor)

        inv_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.inv_tree.yview)
        self.inv_tree.configure(yscrollcommand=inv_scroll.set)
        self.inv_tree.pack(side="left", fill="both", expand=True)
        inv_scroll.pack(side="right", fill="y")

        self.inv_tree.bind("<<TreeviewSelect>>", self.on_item_select)

    def _validate_item_inputs(self):
        code = self.item_code_entry.get().strip().upper()
        name = self.item_name_entry.get().strip()
        category = self.category_combo.get().strip()

        if not code or not name or not category:
            messagebox.showwarning("Validation Error", "Item Code, Item Name, and Category are required.")
            return None

        try:
            wholesale_price = float(self.wholesale_entry.get().strip())
            retail_price = float(self.retail_entry.get().strip())
            stock_units = int(self.stock_spinbox.get().strip())
        except ValueError:
            messagebox.showerror(
                "Invalid Number",
                "Wholesale Price and Retail Price must be valid numbers, and Stock Units must be an integer.",
            )
            return None

        if wholesale_price < 0 or retail_price < 0 or stock_units < 0:
            messagebox.showwarning("Validation Error", "Prices and Stock Units cannot be negative.")
            return None

        return code, name, category, wholesale_price, retail_price, stock_units

    def add_item(self):
        validated = self._validate_item_inputs()
        if not validated:
            return
        try:
            self.db.add_item(*validated)
            messagebox.showinfo("Success", f"Item '{validated[1]}' added under category '{validated[2]}'.")
            self.clear_item_form()
            self.refresh_all()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Code", f"Item Code '{validated[0]}' already exists.")
        except sqlite3.Error as exc:
            messagebox.showerror("Database Error", str(exc))

    def update_item(self):
        if self.selected_item_id is None:
            messagebox.showwarning("Selection Required", "Select an item from the table before updating.")
            return
        validated = self._validate_item_inputs()
        if not validated:
            return
        try:
            self.db.update_item(self.selected_item_id, *validated)
            messagebox.showinfo("Updated", f"Item '{validated[1]}' updated successfully.")
            self.clear_item_form()
            self.refresh_all()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Code", f"Item Code '{validated[0]}' already belongs to another item.")
        except sqlite3.Error as exc:
            messagebox.showerror("Database Error", str(exc))

    def delete_item(self):
        if self.selected_item_id is None:
            messagebox.showwarning("Selection Required", "Select an item from the table before deleting.")
            return
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete the selected item?"):
            return
        try:
            self.db.delete_item(self.selected_item_id)
            messagebox.showinfo("Deleted", "Item removed from inventory.")
            self.clear_item_form()
            self.refresh_all()
        except sqlite3.Error as exc:
            messagebox.showerror("Database Error", str(exc))

    def on_item_select(self, _event):
        selected = self.inv_tree.selection()
        if not selected:
            return
        values = self.inv_tree.item(selected[0], "values")
        self.selected_item_id = int(values[0])

        self.item_code_entry.delete(0, tk.END)
        self.item_code_entry.insert(0, values[1])

        self.item_name_entry.delete(0, tk.END)
        self.item_name_entry.insert(0, values[2])

        self.category_combo.set(values[3])

        self.wholesale_entry.delete(0, tk.END)
        self.wholesale_entry.insert(0, values[4])

        self.retail_entry.delete(0, tk.END)
        self.retail_entry.insert(0, values[5])

        self.stock_spinbox.delete(0, tk.END)
        self.stock_spinbox.insert(0, values[6])

    def clear_item_form(self):
        self.selected_item_id = None
        for entry in (self.item_code_entry, self.item_name_entry, self.wholesale_entry, self.retail_entry):
            entry.delete(0, tk.END)
        self.category_combo.set("")
        self.stock_spinbox.delete(0, tk.END)
        self.stock_spinbox.insert(0, "0")
        self.inv_tree.selection_remove(self.inv_tree.selection())

    def reset_inventory_search(self):
        self.inv_search_entry.delete(0, tk.END)
        self.inv_filter_combo.current(0)
        self.refresh_inventory_table()

    def refresh_inventory_table(self):
        for row in self.inv_tree.get_children():
            self.inv_tree.delete(row)
        rows = self.db.fetch_items(
            search_term=self.inv_search_entry.get().strip(),
            category_filter=self.inv_filter_combo.get(),
        )
        for idx, row in enumerate(rows):
            tag = "even" if idx % 2 == 0 else "odd"
            formatted = (row[0], row[1], row[2], row[3], f"{row[4]:.2f}", f"{row[5]:.2f}", row[6])
            self.inv_tree.insert("", tk.END, values=formatted, tags=(tag,))

    # =========================================================================
    # TAB 2: CUSTOMERS MANAGEMENT (CRUD + SEARCH)
    # =========================================================================

    def _build_customers_tab(self):
        form_frame = ttk.LabelFrame(
            self.customers_tab, text="  Customer Details  ", style="Section.TLabelframe", padding=12
        )
        form_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(form_frame, text="Customer Name:*", style="Card.TLabel").grid(row=0, column=0, sticky="w", padx=6, pady=6)
        self.cust_name_entry = ttk.Entry(form_frame, width=30)
        self.cust_name_entry.grid(row=0, column=1, sticky="w", padx=6, pady=6)

        ttk.Label(form_frame, text="Phone Number:*", style="Card.TLabel").grid(row=0, column=2, sticky="w", padx=6, pady=6)
        self.cust_phone_entry = ttk.Entry(form_frame, width=20)
        self.cust_phone_entry.grid(row=0, column=3, sticky="w", padx=6, pady=6)

        ttk.Label(form_frame, text="GST Number (Optional):", style="Card.TLabel").grid(row=0, column=4, sticky="w", padx=6, pady=6)
        self.cust_gst_entry = ttk.Entry(form_frame, width=22)
        self.cust_gst_entry.grid(row=0, column=5, sticky="w", padx=6, pady=6)

        btn_frame = ttk.Frame(form_frame, style="Card.TFrame")
        btn_frame.grid(row=1, column=0, columnspan=6, sticky="w", pady=(10, 2))
        ttk.Button(btn_frame, text="+ Add Customer", style="Primary.TButton", command=self.add_customer).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Update Selected", style="Warning.TButton", command=self.update_customer).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Delete Selected", style="Danger.TButton", command=self.delete_customer).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Clear Form", style="Secondary.TButton", command=self.clear_customer_form).pack(side="left")

        search_frame = ttk.Frame(self.customers_tab)
        search_frame.pack(fill="x", pady=(0, 8))
        ttk.Label(search_frame, text="Search Customer (Name / Phone / GST):").pack(side="left", padx=(0, 6))
        self.cust_search_entry = ttk.Entry(search_frame, width=34)
        self.cust_search_entry.pack(side="left")
        self.cust_search_entry.bind("<KeyRelease>", lambda _e: self.refresh_customers_table())

        table_frame = ttk.Frame(self.customers_tab)
        table_frame.pack(fill="both", expand=True)

        cols = ("cust_id", "name", "phone", "gst_number")
        self.cust_tree = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")
        for col, (label, width) in {
            "cust_id": ("ID", 65),
            "name": ("Customer Name", 320),
            "phone": ("Phone Number", 190),
            "gst_number": ("GST Number", 240),
        }.items():
            self.cust_tree.heading(col, text=label)
            self.cust_tree.column(col, width=width, anchor="w")

        cust_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.cust_tree.yview)
        self.cust_tree.configure(yscrollcommand=cust_scroll.set)
        self.cust_tree.pack(side="left", fill="both", expand=True)
        cust_scroll.pack(side="right", fill="y")

        self.cust_tree.bind("<<TreeviewSelect>>", self.on_customer_select)

    def _validate_customer_inputs(self):
        name = self.cust_name_entry.get().strip()
        phone = self.cust_phone_entry.get().strip()
        gst = self.cust_gst_entry.get().strip().upper()

        if not name or not phone:
            messagebox.showwarning("Validation Error", "Customer Name and Phone Number are required.")
            return None
        if not phone.isdigit() or len(phone) < 10:
            messagebox.showwarning("Validation Error", "Phone Number must contain at least 10 digits.")
            return None
        return name, phone, gst

    def add_customer(self):
        validated = self._validate_customer_inputs()
        if not validated:
            return
        try:
            self.db.add_customer(*validated)
            messagebox.showinfo("Success", f"Customer '{validated[0]}' added.")
            self.clear_customer_form()
            self.refresh_all()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Phone", f"Phone number '{validated[1]}' is already registered.")
        except sqlite3.Error as exc:
            messagebox.showerror("Database Error", str(exc))

    def update_customer(self):
        if self.selected_cust_id is None:
            messagebox.showwarning("Selection Required", "Select a customer from the table first.")
            return
        validated = self._validate_customer_inputs()
        if not validated:
            return
        try:
            self.db.update_customer(self.selected_cust_id, *validated)
            messagebox.showinfo("Updated", f"Customer '{validated[0]}' updated.")
            self.clear_customer_form()
            self.refresh_all()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Phone", f"Phone number '{validated[1]}' already belongs to another customer.")
        except sqlite3.Error as exc:
            messagebox.showerror("Database Error", str(exc))

    def delete_customer(self):
        if self.selected_cust_id is None:
            messagebox.showwarning("Selection Required", "Select a customer to delete.")
            return
        if not messagebox.askyesno("Confirm Delete", "Delete the selected customer?"):
            return
        try:
            self.db.delete_customer(self.selected_cust_id)
            messagebox.showinfo("Deleted", "Customer deleted.")
            self.clear_customer_form()
            self.refresh_all()
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Cannot Delete",
                "This customer has existing invoices and cannot be deleted (Foreign Key constraint).",
            )
        except sqlite3.Error as exc:
            messagebox.showerror("Database Error", str(exc))

    def on_customer_select(self, _event):
        selected = self.cust_tree.selection()
        if not selected:
            return
        values = self.cust_tree.item(selected[0], "values")
        self.selected_cust_id = int(values[0])

        self.cust_name_entry.delete(0, tk.END)
        self.cust_name_entry.insert(0, values[1])

        self.cust_phone_entry.delete(0, tk.END)
        self.cust_phone_entry.insert(0, values[2])

        self.cust_gst_entry.delete(0, tk.END)
        self.cust_gst_entry.insert(0, values[3])

    def clear_customer_form(self):
        self.selected_cust_id = None
        for entry in (self.cust_name_entry, self.cust_phone_entry, self.cust_gst_entry):
            entry.delete(0, tk.END)
        self.cust_tree.selection_remove(self.cust_tree.selection())

    def refresh_customers_table(self):
        for row in self.cust_tree.get_children():
            self.cust_tree.delete(row)
        for idx, row in enumerate(self.db.fetch_customers(self.cust_search_entry.get().strip())):
            tag = "even" if idx % 2 == 0 else "odd"
            self.cust_tree.insert("", tk.END, values=row, tags=(tag,))

    # =========================================================================
    # TAB 3: BILLING COUNTER (CART + INVOICES + PRINT/PDF EXPORT)
    # =========================================================================

    def _build_billing_tab(self):
        top_frame = ttk.LabelFrame(
            self.billing_tab, text="  Create New Bill  ", style="Section.TLabelframe", padding=10
        )
        top_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(top_frame, text="Customer:*", style="Card.TLabel").grid(row=0, column=0, sticky="w", padx=6, pady=5)
        self.bill_cust_combo = ttk.Combobox(top_frame, state="readonly", width=36)
        self.bill_cust_combo.grid(row=0, column=1, sticky="w", padx=6, pady=5)

        ttk.Label(top_frame, text="Price Mode:*", style="Card.TLabel").grid(row=0, column=2, sticky="w", padx=6, pady=5)
        self.price_mode_combo = ttk.Combobox(
            top_frame, values=("Retail", "Wholesale"), state="readonly", width=14
        )
        self.price_mode_combo.current(0)
        self.price_mode_combo.grid(row=0, column=3, sticky="w", padx=6, pady=5)

        ttk.Label(top_frame, text="Select Item:*", style="Card.TLabel").grid(row=1, column=0, sticky="w", padx=6, pady=5)
        self.bill_item_combo = ttk.Combobox(top_frame, state="readonly", width=52)
        self.bill_item_combo.grid(row=1, column=1, columnspan=2, sticky="w", padx=6, pady=5)

        ttk.Label(top_frame, text="Packs / Units:*", style="Card.TLabel").grid(row=1, column=3, sticky="e", padx=6, pady=5)
        self.qty_spinbox = tk.Spinbox(top_frame, from_=1, to=1000, width=8)
        self.qty_spinbox.grid(row=1, column=4, sticky="w", padx=6, pady=5)

        ttk.Button(
            top_frame, text="+ Add to Cart", style="Primary.TButton", command=self.add_to_cart
        ).grid(row=1, column=5, padx=10, pady=5)

        cart_frame = ttk.LabelFrame(
            self.billing_tab, text="  Billing Cart  ", style="Section.TLabelframe", padding=8
        )
        cart_frame.pack(fill="both", expand=True, pady=(0, 8))

        cart_cols = ("code", "name", "mode", "unit_price", "qty", "line_total")
        self.cart_tree = ttk.Treeview(cart_frame, columns=cart_cols, show="headings", height=5)
        for col, (label, width) in {
            "code": ("Item Code", 105),
            "name": ("Item Name", 300),
            "mode": ("Mode", 100),
            "unit_price": ("Unit Price (Rs.)", 125),
            "qty": ("Packs / Units", 105),
            "line_total": ("Line Total (Rs.)", 135),
        }.items():
            self.cart_tree.heading(col, text=label)
            anchor = "e" if col in ("unit_price", "qty", "line_total") else "w"
            self.cart_tree.column(col, width=width, anchor=anchor)

        cart_scroll = ttk.Scrollbar(cart_frame, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=cart_scroll.set)
        self.cart_tree.pack(side="left", fill="both", expand=True)
        cart_scroll.pack(side="right", fill="y")

        checkout_frame = ttk.Frame(self.billing_tab, style="Card.TFrame", padding=(10, 8))
        checkout_frame.pack(fill="x", pady=(0, 8))

        ttk.Button(
            checkout_frame, text="Remove Item", style="Danger.TButton", command=self.remove_from_cart
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            checkout_frame, text="Clear Cart", style="Secondary.TButton", command=self.clear_cart
        ).pack(side="left")

        ttk.Button(
            checkout_frame,
            text="Generate Invoice & Print / PDF",
            style="Success.TButton",
            command=self.generate_invoice,
        ).pack(side="right", padx=(10, 0))

        self.total_label = ttk.Label(checkout_frame, text="Total: Rs. 0.00", style="Total.TLabel")
        self.total_label.pack(side="right", padx=14)

        self.discount_entry = ttk.Entry(checkout_frame, width=10)
        self.discount_entry.insert(0, "0")
        self.discount_entry.pack(side="right", padx=(4, 12))
        self.discount_entry.bind("<KeyRelease>", lambda _e: self._update_cart_totals())

        ttk.Label(checkout_frame, text="Discount (Rs.):", style="Card.TLabel").pack(side="right")

        self.subtotal_label = ttk.Label(checkout_frame, text="Subtotal: Rs. 0.00", style="Subtotal.TLabel")
        self.subtotal_label.pack(side="right", padx=14)

        inv_hist_frame = ttk.LabelFrame(
            self.billing_tab,
            text="  Recent Saved Invoices (Database Table: invoices)  ",
            style="Section.TLabelframe",
            padding=8,
        )
        inv_hist_frame.pack(fill="both", expand=True)

        inv_cols = ("inv_id", "customer", "inv_date", "subtotal", "discount", "total_amount")
        self.invoices_tree = ttk.Treeview(inv_hist_frame, columns=inv_cols, show="headings", height=4)
        for col, (label, width) in {
            "inv_id": ("Inv ID", 70),
            "customer": ("Customer", 260),
            "inv_date": ("Invoice Date", 175),
            "subtotal": ("Subtotal (Rs.)", 120),
            "discount": ("Discount (Rs.)", 120),
            "total_amount": ("Total (Rs.)", 125),
        }.items():
            self.invoices_tree.heading(col, text=label)
            anchor = "e" if col in ("subtotal", "discount", "total_amount") else "w"
            self.invoices_tree.column(col, width=width, anchor=anchor)

        hist_scroll = ttk.Scrollbar(inv_hist_frame, orient="vertical", command=self.invoices_tree.yview)
        self.invoices_tree.configure(yscrollcommand=hist_scroll.set)
        self.invoices_tree.pack(side="left", fill="both", expand=True)
        hist_scroll.pack(side="right", fill="y")

    def refresh_billing_dropdowns(self):
        customers = self.db.fetch_customers()
        self.customer_map = {f"{c[0]} - {c[1]} ({c[2]})": c[0] for c in customers}
        self.customer_details = {c[0]: c for c in customers}

        cust_labels = list(self.customer_map.keys())
        self.bill_cust_combo["values"] = cust_labels
        if cust_labels and self.bill_cust_combo.get() not in cust_labels:
            self.bill_cust_combo.current(0)

        items = self.db.fetch_items()
        self.item_map = {
            f"{it[1]} | {it[2]} (W: Rs.{it[4]:.2f} / R: Rs.{it[5]:.2f} | Stock: {it[6]})": it
            for it in items
        }
        item_labels = list(self.item_map.keys())
        self.bill_item_combo["values"] = item_labels
        if item_labels:
            self.bill_item_combo.current(0)

    def add_to_cart(self):
        selected_label = self.bill_item_combo.get()
        if not selected_label or selected_label not in self.item_map:
            messagebox.showwarning("No Item Selected", "Please choose an item to add.")
            return

        try:
            qty = int(self.qty_spinbox.get().strip())
        except ValueError:
            messagebox.showerror("Invalid Quantity", "Packs / Units must be a valid whole number.")
            return

        if qty <= 0:
            messagebox.showwarning("Invalid Quantity", "Quantity must be at least 1.")
            return

        item = self.item_map[selected_label]
        item_id, item_code, name, _cat, wholesale_price, retail_price, stock_units = item
        mode = self.price_mode_combo.get()
        unit_price = wholesale_price if mode == "Wholesale" else retail_price

        existing_qty = sum(c["qty"] for c in self.cart_items if c["item_id"] == item_id)
        if existing_qty + qty > stock_units:
            messagebox.showwarning(
                "Insufficient Stock",
                f"Only {stock_units} units available for '{name}'. Already in cart: {existing_qty}.",
            )
            return

        for entry in self.cart_items:
            if entry["item_id"] == item_id and entry["mode"] == mode:
                entry["qty"] += qty
                entry["line_total"] = entry["qty"] * entry["unit_price"]
                self._refresh_cart_tree()
                return

        self.cart_items.append({
            "item_id": item_id,
            "code": item_code,
            "name": name,
            "mode": mode,
            "unit_price": unit_price,
            "qty": qty,
            "line_total": unit_price * qty,
        })
        self._refresh_cart_tree()

    def remove_from_cart(self):
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Select an item in the Billing Cart to remove.")
            return
        idx = self.cart_tree.index(selected[0])
        self.cart_items.pop(idx)
        self._refresh_cart_tree()

    def clear_cart(self):
        self.cart_items.clear()
        self.discount_entry.delete(0, tk.END)
        self.discount_entry.insert(0, "0")
        self._refresh_cart_tree()

    def _refresh_cart_tree(self):
        for row in self.cart_tree.get_children():
            self.cart_tree.delete(row)
        for idx, entry in enumerate(self.cart_items):
            tag = "even" if idx % 2 == 0 else "odd"
            self.cart_tree.insert("", tk.END, values=(
                entry["code"],
                entry["name"],
                entry["mode"],
                f"{entry['unit_price']:.2f}",
                entry["qty"],
                f"{entry['line_total']:.2f}",
            ), tags=(tag,))
        self._update_cart_totals()

    def _update_cart_totals(self):
        subtotal = sum(entry["line_total"] for entry in self.cart_items)
        try:
            discount = float(self.discount_entry.get().strip() or 0)
        except ValueError:
            discount = 0.0
        total = max(0.0, subtotal - discount)
        self.subtotal_label.config(text=f"Subtotal: Rs. {subtotal:.2f}")
        self.total_label.config(text=f"Total: Rs. {total:.2f}")

    def generate_invoice(self):
        cust_label = self.bill_cust_combo.get()
        if not cust_label or cust_label not in self.customer_map:
            messagebox.showwarning("Customer Required", "Please select a customer before billing.")
            return
        if not self.cart_items:
            messagebox.showwarning("Empty Cart", "Add at least one item to the Billing Cart.")
            return

        subtotal = round(sum(entry["line_total"] for entry in self.cart_items), 2)
        try:
            discount = round(float(self.discount_entry.get().strip() or 0), 2)
        except ValueError:
            messagebox.showerror("Invalid Discount", "Discount must be a numeric value.")
            return

        if discount < 0 or discount > subtotal:
            messagebox.showwarning("Invalid Discount", "Discount must be between 0 and the Subtotal.")
            return

        total_amount = round(subtotal - discount, 2)
        cust_id = self.customer_map[cust_label]
        customer_info = self.customer_details[cust_id]
        billed_items = [dict(item) for item in self.cart_items]

        try:
            inv_id, inv_date = self.db.create_invoice(
                cust_id, subtotal, discount, total_amount, billed_items
            )
            self.clear_cart()
            self.refresh_all()

            self._show_print_dialog(
                inv_id, inv_date, customer_info, billed_items, subtotal, discount, total_amount
            )
        except ValueError as exc:
            messagebox.showwarning("Stock Error", str(exc))
        except sqlite3.Error as exc:
            messagebox.showerror("Database Error", str(exc))

    def _show_print_dialog(
        self, inv_id, inv_date, customer_info, billed_items, subtotal, discount, total_amount
    ):
        t = THEMES[self.current_theme]
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Invoice #{inv_id} Saved - Print / PDF")
        dialog.geometry("540x340")
        dialog.resizable(False, False)
        dialog.configure(bg=t["bg"])
        dialog.transient(self.root)
        dialog.grab_set()

        card = ttk.Frame(dialog, style="Card.TFrame", padding=20)
        card.pack(fill="both", expand=True, padx=14, pady=14)

        ttk.Label(
            card,
            text=f"Invoice #{inv_id} Saved Successfully!",
            style="Total.TLabel",
        ).pack(pady=(0, 8))

        ttk.Label(
            card,
            text=(
                f"Customer: {customer_info[1]}\n"
                f"Date: {inv_date}\n"
                f"Total Paid: Rs. {total_amount:.2f}\n\n"
                "Choose a format to Print or Save as PDF:"
            ),
            style="Card.TLabel",
            justify="center",
        ).pack(pady=(0, 14))

        def open_format(paper_size):
            generate_and_open_invoice(
                inv_id, inv_date, customer_info, billed_items,
                subtotal, discount, total_amount, paper_size=paper_size,
            )
            dialog.destroy()

        btn_row = ttk.Frame(card, style="Card.TFrame")
        btn_row.pack(pady=4)

        ttk.Button(
            btn_row,
            text="A4 Invoice (Print / PDF)",
            style="Primary.TButton",
            command=lambda: open_format("A4"),
        ).pack(side="left", padx=6)

        ttk.Button(
            btn_row,
            text="Small 80mm Receipt (Print / PDF)",
            style="Success.TButton",
            command=lambda: open_format("80mm"),
        ).pack(side="left", padx=6)

        ttk.Button(
            card,
            text="Close Without Printing",
            style="Secondary.TButton",
            command=dialog.destroy,
        ).pack(pady=(12, 0))

    def refresh_invoices_table(self):
        for row in self.invoices_tree.get_children():
            self.invoices_tree.delete(row)
        for idx, row in enumerate(self.db.fetch_invoices()):
            tag = "even" if idx % 2 == 0 else "odd"
            formatted = (row[0], row[1], row[2], f"{row[3]:.2f}", f"{row[4]:.2f}", f"{row[5]:.2f}")
            self.invoices_tree.insert("", tk.END, values=formatted, tags=(tag,))


if __name__ == "__main__":
    root = tk.Tk()
    app = StationeryApp(root)
    root.mainloop()