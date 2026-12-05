# Stationery Wholesale Inventory & Retail Billing Counter

A desktop Point-of-Sale (POS) and inventory management application built with Python, Tkinter (`ttk`), and SQLite3.

## Features
- **Inventory Management (CRUD):** Add, search, filter, update, and delete items with separate Wholesale and Retail prices. Supports default categories (`Paper`, `Writing`, `Desk Supplies`) as well as custom user-typed categories.
- **Customer Management (CRUD):** Maintain retail and wholesale customer records with unique phone numbers and optional GST numbers.
- **Billing Counter:** Switch between Retail and Wholesale pricing, manage a live billing cart (`ttk.Treeview`), apply discounts, and automatically deduct sold stock inside an atomic SQLite transaction.
- **Print & PDF Export:** Export generated bills in either **A4 Invoice** or **Small 80mm Thermal Receipt** layout for direct printing or saving as PDF.
- **UI & Safety:** Includes a live KPI summary strip, Dark/Light theme toggle, parameterized `?` SQL queries (SQL injection prevention), and input/database validation with `messagebox` alerts.

## Project Structure
- `main.py` — Tkinter GUI, theme engine, event bindings, and input validation.
- `database.py` — SQLite3 schema (`items`, `customers`, `invoices`), foreign key enforcement, and parameterized CRUD operations.
- `invoice_printer.py` — Generates print/PDF-ready A4 and 80mm HTML invoices.

## How to Run
1. Ensure Python 3.x (with built-in `tkinter` and `sqlite3`) is installed.
2. Open a terminal in the project folder and run:
   ```bash
   python main.py