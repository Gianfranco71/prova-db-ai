print("SEED FILE STARTED")

"""
seed.py — Creates the SQLite database and fills it with sample data.
Run once before starting the server: python seed.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path("store.db")


def create_tables(conn: sqlite3.Connection):
    conn.executescript("""
        -- Drop tables if re-running the script
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS customers;

        -- customers: people who buy things
        CREATE TABLE customers (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            email      TEXT    UNIQUE NOT NULL,
            city       TEXT,
            joined     TEXT    DEFAULT (date('now'))
        );

        -- products: things for sale
        CREATE TABLE products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            category    TEXT,
            price       REAL    NOT NULL,
            stock       INTEGER DEFAULT 0
        );

        -- orders: who bought what
        CREATE TABLE orders (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id  INTEGER NOT NULL REFERENCES customers(id),
            product_id   INTEGER NOT NULL REFERENCES products(id),
            quantity     INTEGER NOT NULL DEFAULT 1,
            total_price  REAL    NOT NULL,
            order_date   TEXT    DEFAULT (date('now'))
        );
    """)
    print("✓ Tables created")


def seed_data(conn: sqlite3.Connection):
    customers = [
        ("Alice Johnson", "alice@example.com", "Boston"),
        ("Bob Smith",     "bob@example.com",   "New York"),
        ("Carol White",   "carol@example.com", "Chicago"),
        ("David Lee",     "david@example.com", "Austin"),
        ("Eva Martinez",  "eva@example.com",   "Seattle"),
    ]
    conn.executemany(
        "INSERT INTO customers (name, email, city) VALUES (?, ?, ?)",
        customers
    )
    print(f"✓ Inserted {len(customers)} customers")

    products = [
        ("Laptop Pro",          "Electronics", 999.99, 15),
        ("Wireless Mouse",      "Electronics",  29.99, 80),
        ("Desk Lamp",           "Home Office",  44.50, 40),
        ("Python Book",         "Books",        39.95, 60),
        ("Mechanical Keyboard", "Electronics", 129.00, 25),
        ("Notebook (paper)",    "Stationery",   12.99, 200),
        ("USB-C Hub",           "Electronics",  49.99, 55),
        ("Standing Desk",       "Furniture",   349.00, 10),
    ]
    conn.executemany(
        "INSERT INTO products (name, category, price, stock) VALUES (?, ?, ?, ?)",
        products
    )
    print(f"✓ Inserted {len(products)} products")

    # (customer_id, product_id, quantity, total_price, order_date)
    orders = [
        (1, 1, 1,  999.99, "2024-11-01"),
        (1, 2, 2,   59.98, "2024-11-03"),
        (2, 4, 1,   39.95, "2024-11-05"),
        (2, 5, 1,  129.00, "2024-11-07"),
        (3, 3, 2,   89.00, "2024-11-10"),
        (3, 6, 5,   64.95, "2024-11-12"),
        (4, 7, 1,   49.99, "2024-11-15"),
        (4, 8, 1,  349.00, "2024-11-18"),
        (5, 1, 1,  999.99, "2024-11-20"),
        (5, 2, 1,   29.99, "2024-11-22"),
        (1, 4, 2,   79.90, "2024-12-01"),
        (2, 7, 2,   99.98, "2024-12-03"),
    ]
    conn.executemany(
        """INSERT INTO orders (customer_id, product_id, quantity, total_price, order_date)
           VALUES (?, ?, ?, ?, ?)""",
        orders
    )
    print(f"✓ Inserted {len(orders)} orders")


def main():
    if DB_PATH.exists():
        print(f"Note: {DB_PATH} already exists — it will be recreated.")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    create_tables(conn)
    seed_data(conn)
    conn.commit()
    conn.close()

    print(f"\n✅ Database ready at: {DB_PATH.resolve()}")


if __name__ == "__main__":
    main()