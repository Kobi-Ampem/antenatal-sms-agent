"""SQLite storage: registered women, every message in and out, midwife alerts, sent reminders."""

import sqlite3
from datetime import date, datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS women (
    phone TEXT PRIMARY KEY, due_date TEXT, active INTEGER NOT NULL DEFAULT 1, joined_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY, phone TEXT NOT NULL, direction TEXT NOT NULL, text TEXT NOT NULL,
    kind TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY, phone TEXT NOT NULL, level TEXT NOT NULL, signs TEXT NOT NULL,
    message TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reminders_sent (
    phone TEXT NOT NULL, week INTEGER NOT NULL, at TEXT NOT NULL, PRIMARY KEY (phone, week));
"""


class Store:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def register(self, phone: str, due: date, now: datetime) -> None:
        self.db.execute(
            "INSERT INTO women (phone, due_date, active, joined_at) VALUES (?, ?, 1, ?) "
            "ON CONFLICT(phone) DO UPDATE SET due_date = excluded.due_date, active = 1",
            (phone, due.isoformat(), now.isoformat()))
        self.db.commit()

    def stop(self, phone: str) -> None:
        self.db.execute("UPDATE women SET active = 0 WHERE phone = ?", (phone,))
        self.db.commit()

    def woman(self, phone: str) -> sqlite3.Row | None:
        return self.db.execute("SELECT * FROM women WHERE phone = ?", (phone,)).fetchone()

    def active_women(self) -> list[sqlite3.Row]:
        return self.db.execute("SELECT * FROM women WHERE active = 1 AND due_date IS NOT NULL").fetchall()

    def log(self, phone: str, direction: str, text: str, kind: str, now: datetime) -> None:
        self.db.execute("INSERT INTO messages (phone, direction, text, kind, at) VALUES (?, ?, ?, ?, ?)",
                        (phone, direction, text, kind, now.isoformat()))
        self.db.commit()

    def messages(self, phone: str | None = None) -> list[sqlite3.Row]:
        if phone is None:
            return self.db.execute("SELECT * FROM messages ORDER BY id").fetchall()
        return self.db.execute("SELECT * FROM messages WHERE phone = ? ORDER BY id", (phone,)).fetchall()

    def alert(self, phone: str, level: str, signs: str, message: str, now: datetime) -> None:
        self.db.execute("INSERT INTO alerts (phone, level, signs, message, at) VALUES (?, ?, ?, ?, ?)",
                        (phone, level, signs, message, now.isoformat()))
        self.db.commit()

    def alerts(self) -> list[sqlite3.Row]:
        return self.db.execute("SELECT * FROM alerts ORDER BY id").fetchall()

    def mark_reminder(self, phone: str, week: int, now: datetime) -> bool:
        """Records a reminder; False if it was already sent (so it is never sent twice)."""
        cur = self.db.execute("INSERT OR IGNORE INTO reminders_sent (phone, week, at) VALUES (?, ?, ?)",
                              (phone, week, now.isoformat()))
        self.db.commit()
        return cur.rowcount == 1
