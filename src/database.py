import sqlite3

from contextlib import contextmanager

from src.config import DATABASE_PATH


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    email TEXT NOT NULL,
    role TEXT NOT NULL CHECK (
        role IN ('admin', 'operations', 'supervisor')
    ),
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS chat_links (
    chat_id TEXT PRIMARY KEY,
    customer_ref TEXT NOT NULL,
    verified_by INTEGER NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (verified_by) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_message_id TEXT UNIQUE,
    chat_id TEXT NOT NULL,
    job_id TEXT,
    question TEXT NOT NULL,
    draft TEXT,
    evidence_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'manual_review'
        CHECK (status IN (
            'manual_review',
            'pending_review',
            'approved',
            'rejected',
            'sending',
            'sent',
            'send_failed'
        )),
    assigned_to INTEGER,
    approved_by INTEGER,
    approved_at TEXT,
    sent_at TEXT,
    reminder_sent_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (assigned_to) REFERENCES users(id),
    FOREIGN KEY (approved_by) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    ticket_id INTEGER,
    action TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (ticket_id) REFERENCES tickets(id)
);

CREATE TABLE IF NOT EXISTS system_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ticket_status
ON tickets(status);

CREATE INDEX IF NOT EXISTS idx_ticket_reviewer
ON tickets(assigned_to);

CREATE INDEX IF NOT EXISTS idx_ticket_created
ON tickets(created_at);
"""


@contextmanager
def connection():

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    conn = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=10,
    )

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 10000")

    try:

        yield conn

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


def initialize():

    with connection() as conn:

        conn.execute("PRAGMA journal_mode = WAL")

        conn.executescript(SCHEMA)


def audit(action, user_id=None, ticket_id=None):

    with connection() as conn:

        conn.execute(
            """
            INSERT INTO audit_logs
            (user_id, ticket_id, action)
            VALUES (?, ?, ?)
            """,
            (user_id, ticket_id, action),
        )


if __name__ == "__main__":

    initialize()

    with connection() as conn:

        tables = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()

    print("=" * 45)
    print("APPLICATION DATABASE")
    print("=" * 45)

    for table in tables:

        print("Created:", table["name"])

    print("Total tables:", len(tables))
    print("Database initialization: SUCCESS")
