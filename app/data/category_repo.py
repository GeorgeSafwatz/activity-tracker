from __future__ import annotations

import sqlite3

from app.data.database import Database
from app.models.category import Category


class CategoryRepository:
    """Data access layer for categories."""

    def __init__(self, db: Database) -> None:
        self._db = db

    @staticmethod
    def _to_model(row: sqlite3.Row) -> Category:
        return Category(
            id=int(row["id"]),
            name=str(row["name"]),
            color=str(row["color"]),
            is_default=bool(row["is_default"]),
        )

    def get_all(self) -> list[Category]:
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT id, name, color, is_default FROM categories ORDER BY is_default DESC, name ASC"
            ).fetchall()
        return [self._to_model(r) for r in rows]

    def get_by_id(self, category_id: int) -> Category | None:
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT id, name, color, is_default FROM categories WHERE id = ?",
                (category_id,),
            ).fetchone()
        return self._to_model(row) if row else None

    def get_by_name(self, name: str) -> Category | None:
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT id, name, color, is_default FROM categories WHERE name = ? COLLATE NOCASE",
                (name.strip(),),
            ).fetchone()
        return self._to_model(row) if row else None

    def create(self, name: str, color: str) -> Category:
        clean_name = name.strip()
        with self._db.connect() as conn:
            cursor = conn.execute(
                "INSERT INTO categories (name, color, is_default) VALUES (?, ?, 0)",
                (clean_name, color),
            )
            if cursor.lastrowid is None:
                raise RuntimeError("Failed to retrieve inserted category ID.")
            new_id = cursor.lastrowid
        return Category(id=new_id, name=clean_name, color=color, is_default=False)

    def update(self, category_id: int, name: str, color: str) -> None:
        with self._db.connect() as conn:
            conn.execute(
                "UPDATE categories SET name = ?, color = ? WHERE id = ?",
                (name.strip(), color, category_id),
            )

    def delete(self, category_id: int) -> bool:
        """Delete a category only if no activities reference it."""
        with self._db.connect() as conn:
            used = conn.execute(
                "SELECT 1 FROM activities WHERE category_id = ? LIMIT 1",
                (category_id,),
            ).fetchone()
            if used:
                return False
            cursor = conn.execute(
                "DELETE FROM categories WHERE id = ?",
                (category_id,),
            )
            return cursor.rowcount > 0