import sqlite3
from datetime import date
from werkzeug.security import generate_password_hash

DB_PATH = "restaurant.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS restaurant_tables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            capacity INTEGER NOT NULL CHECK(capacity > 0),
            zone TEXT NOT NULL DEFAULT 'Main',
            is_active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            party_size INTEGER NOT NULL CHECK(party_size > 0),
            reservation_date TEXT NOT NULL,
            reservation_time TEXT NOT NULL,
            table_id INTEGER,
            status TEXT NOT NULL DEFAULT 'confirmed',
            notes TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (table_id) REFERENCES restaurant_tables(id)
        );

        CREATE TABLE IF NOT EXISTS waiting_list (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            party_size INTEGER NOT NULL CHECK(party_size > 0),
            joined_at TEXT NOT NULL DEFAULT (datetime('now')),
            status TEXT NOT NULL DEFAULT 'waiting',
            notes TEXT
        );
        """
    )
    conn.commit()

    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("admin", generate_password_hash("admin123")),
        )

    if cur.execute("SELECT COUNT(*) FROM restaurant_tables").fetchone()[0] == 0:
        tables = [
            ("T1", 2, "Window"),
            ("T2", 2, "Window"),
            ("T3", 4, "Main"),
            ("T4", 4, "Main"),
            ("T5", 6, "Main"),
            ("T6", 6, "Patio"),
            ("T7", 8, "Patio"),
            ("T8", 4, "Bar"),
            ("T9", 2, "Bar"),
            ("T10", 10, "Private"),
        ]
        cur.executemany(
            "INSERT INTO restaurant_tables (name, capacity, zone) VALUES (?, ?, ?)",
            tables,
        )

    today = date.today().isoformat()
    if cur.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 0:
        cur.executemany(
            """INSERT INTO reservations
            (customer_name, phone, party_size, reservation_date, reservation_time, table_id, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                ("Priya Sharma", "9876500001", 2, today, "12:00", 1, "confirmed", "Anniversary"),
                ("Rahul Mehta", "9876500002", 4, today, "13:00", 3, "confirmed", ""),
                ("Sneha Patil", "9876500003", 6, today, "19:30", 5, "confirmed", "Birthday"),
                ("Arjun Desai", "9876500004", 2, today, "20:00", 2, "confirmed", ""),
            ],
        )
        cur.execute(
            """INSERT INTO reservations
            (customer_name, phone, party_size, reservation_date, reservation_time, table_id, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ("Cancelled Guest", "9876500005", 4, today, "18:00", None, "cancelled"),
        )

    if cur.execute("SELECT COUNT(*) FROM waiting_list").fetchone()[0] == 0:
        cur.executemany(
            """INSERT INTO waiting_list (customer_name, phone, party_size, status, notes)
            VALUES (?, ?, ?, ?, ?)""",
            [
                ("Vikram Singh", "9876500010", 5, "waiting", "Prefer patio"),
                ("Anita Rao", "9876500011", 3, "waiting", ""),
            ],
        )

    conn.commit()
    conn.close()


def table_is_available(conn, table_id, res_date, res_time, exclude_reservation_id=None):
    q = """
        SELECT id FROM reservations
        WHERE table_id = ? AND reservation_date = ? AND reservation_time = ?
        AND status IN ('confirmed', 'seated')
    """
    params = [table_id, res_date, res_time]
    if exclude_reservation_id:
        q += " AND id != ?"
        params.append(exclude_reservation_id)
    return conn.execute(q, params).fetchone() is None