"""
SQLite connection + schema initialization.
Zero-setup DB per the tech-stack decision (see spec section 3).
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "shoppable.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    item_type TEXT NOT NULL,          -- top / bottom / bag / shoes
    price REAL NOT NULL,
    image_url TEXT NOT NULL,
    embedding_vector TEXT             -- JSON-serialized CLIP embedding
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS creators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    handle TEXT UNIQUE NOT NULL,
    phone TEXT UNIQUE NOT NULL,       -- one creator profile per phone number
    bio_code TEXT NOT NULL,
    verified_credit_count INTEGER NOT NULL DEFAULT 0,
    is_verified INTEGER NOT NULL DEFAULT 0   -- 0/1, bio-code presence confirmed
);

CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    creator_handle TEXT NOT NULL,     -- free-typed text, no verification at write time
    status TEXT NOT NULL DEFAULT 'pending',  -- pending / verified_pending_return / verified
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    creator_code_used TEXT,
    timestamp TEXT NOT NULL DEFAULT (datetime('now')),
    returned INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS creator_codes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id INTEGER NOT NULL,
    code_string TEXT UNIQUE NOT NULL,
    discount_pct INTEGER NOT NULL DEFAULT 10,
    active INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (creator_id) REFERENCES creators(id)
);
"""


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
