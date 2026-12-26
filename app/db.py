import sqlite3
from pathlib import Path

DB_PATH = Path("data/router_intelligence.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT NOT NULL, model TEXT NOT NULL, sku TEXT NOT NULL,
            region TEXT NOT NULL, wifi_class TEXT, bands TEXT, notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(sku, region)
        );
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            channel TEXT NOT NULL,
            currency TEXT NOT NULL,
            url TEXT,
            price_selector TEXT,
            enabled INTEGER NOT NULL DEFAULT 0,
            notes TEXT,
            FOREIGN KEY(product_id) REFERENCES products(id),
            UNIQUE(product_id, channel)
        );
        CREATE TABLE IF NOT EXISTS price_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL,
            price REAL, currency TEXT, price_type TEXT DEFAULT 'regular',
            status TEXT NOT NULL, source_url TEXT,
            collected_at TEXT DEFAULT CURRENT_TIMESTAMP,
            confidence TEXT DEFAULT 'low', note TEXT,
            FOREIGN KEY(listing_id) REFERENCES listings(id)
        );
        """)
