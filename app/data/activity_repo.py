from __future__ import annotations

import sqlite3
from datetime import date, datetime

from app.data.database import Database
from app.models.activity import Activity

_SELECT_JOINED = """
    SELECT
        a.id,
        a.title,
        a.category_id,
        c.name  AS category_name,
        c.color AS category_color,
        a.duration_seconds,
        a.activity_date,
        a.note,
        a.source,
        a.created_at
    FROM activities a
    JOIN categories c ON c.id = a.category_id
"""


class ActivityRepository:
    """Data access layer for logged activities."""

    def __init__(self, db: Database) -> None:
        self._db = db

    @staticmethod
    def _to_model(row: sqlite3.Row) -> Activity:
        return Activity(
            id=int(row["id"]),
            title=str(row["title"]),
            category_id=int(row["category_id"]),
            category_name=str(row["category_name"]),
            category_color=str(row["category_color"]),
            duration_seconds=int(row["duration_seconds"]),
            activity_date=date.fromisoformat(row["activity_date"]),
            note=str(row["note"]),
            source=str(row["source"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def create(
        self,
        title: str,
        category_id: int,
        duration_seconds: int,
        activity_date: date,
        note: str = "",
        source: str = "manual",
    ) -> Activity:
        created_at = datetime.now().isoformat(timespec="seconds")
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO activities
                    (title, category_id, duration_seconds, activity_date, note, source, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title.strip(),
                    category_id,
                    duration_seconds,
                    activity_date.isoformat(),
                    note.strip(),
                    source,
                    created_at,
                ),
            )
            if cursor.lastrowid is None:
                raise RuntimeError("Failed to retrieve inserted activity ID.")
            new_id = cursor.lastrowid
            row = conn.execute(
                f"{_SELECT_JOINED} WHERE a.id = ?",
                (new_id,),
            ).fetchone()
        return self._to_model(row)

    def update(
        self,
        activity_id: int,
        title: str,
        category_id: int,
        duration_seconds: int,
        activity_date: date,
        note: str = "",
    ) -> None:
        with self._db.connect() as conn:
            conn.execute(
                """
                UPDATE activities
                SET title = ?, category_id = ?, duration_seconds = ?,
                    activity_date = ?, note = ?
                WHERE id = ?
                """,
                (
                    title.strip(),
                    category_id,
                    duration_seconds,
                    activity_date.isoformat(),
                    note.strip(),
                    activity_id,
                ),
            )

    def delete(self, activity_id: int) -> bool:
        with self._db.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM activities WHERE id = ?",
                (activity_id,),
            )
            return cursor.rowcount > 0

    def get_by_date(self, target_date: date) -> list[Activity]:
        with self._db.connect() as conn:
            rows = conn.execute(
                f"{_SELECT_JOINED} WHERE a.activity_date = ? ORDER BY a.created_at DESC",
                (target_date.isoformat(),),
            ).fetchall()
        return [self._to_model(r) for r in rows]

    def get_in_range(
        self,
        start_date: date,
        end_date: date,
        category_id: int | None = None,
        search: str = "",
    ) -> list[Activity]:
        clauses = ["a.activity_date BETWEEN ? AND ?"]
        params: list[object] = [start_date.isoformat(), end_date.isoformat()]

        if category_id is not None:
            clauses.append("a.category_id = ?")
            params.append(category_id)

        if search.strip():
            pattern = f"%{search.strip()}%"
            clauses.append("(a.title LIKE ? OR a.note LIKE ?)")
            params.extend([pattern, pattern])

        where_sql = " AND ".join(clauses)
        with self._db.connect() as conn:
            rows = conn.execute(
                f"{_SELECT_JOINED} WHERE {where_sql} ORDER BY a.activity_date DESC, a.created_at DESC",
                tuple(params),
            ).fetchall()
        return [self._to_model(r) for r in rows]

    def get_all(self) -> list[Activity]:
        with self._db.connect() as conn:
            rows = conn.execute(
                f"{_SELECT_JOINED} ORDER BY a.activity_date DESC, a.created_at DESC"
            ).fetchall()
        return [self._to_model(r) for r in rows]