from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.config import DB_PATH, DEFAULT_CATEGORIES, SCHEMA_VERSION

logger = logging.getLogger("daytracker.database")


class Database:
    """Thin SQLite wrapper handling connections, schema setup, and seeding."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        """Create tables if missing and seed default categories."""
        with self.connect() as conn:
            current_version = conn.execute("PRAGMA user_version;").fetchone()[0]

            if current_version < 1:
                self._apply_v1_schema(conn)
                conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION};")
                logger.info("Initialized database schema v%d at %s", SCHEMA_VERSION, self.db_path)

            self._seed_default_categories(conn)

    @staticmethod
    def _apply_v1_schema(conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
                color       TEXT NOT NULL,
                is_default  INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS activities (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                title             TEXT NOT NULL,
                category_id       INTEGER NOT NULL,
                duration_seconds  INTEGER NOT NULL CHECK (duration_seconds > 0),
                activity_date     TEXT NOT NULL,
                note              TEXT NOT NULL DEFAULT '',
                source            TEXT NOT NULL DEFAULT 'manual'
                                  CHECK (source IN ('manual', 'timer')),
                created_at        TEXT NOT NULL,
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
            );

            CREATE INDEX IF NOT EXISTS idx_activities_date
                ON activities(activity_date);

            CREATE INDEX IF NOT EXISTS idx_activities_category
                ON activities(category_id);
            """
        )

    @staticmethod
    def _seed_default_categories(conn: sqlite3.Connection) -> None:
        conn.executemany(
            """
            INSERT OR IGNORE INTO categories (name, color, is_default)
            VALUES (?, ?, 1)
            """,
            DEFAULT_CATEGORIES,
        )