from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .models import Entry


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ClipStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _conn(self):
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        finally:
            con.close()

    def _init_db(self) -> None:
        with self._conn() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    pinned INTEGER NOT NULL DEFAULT 0,
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def _to_entry(self, row: sqlite3.Row) -> Entry:
        return Entry(
            id=int(row["id"]),
            text=str(row["text"]),
            pinned=bool(row["pinned"]),
            tags=json.loads(row["tags_json"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def add(self, text: str) -> Entry:
        now = _utc_now()
        with self._conn() as con:
            cur = con.execute(
                "INSERT INTO entries(text, created_at, updated_at) VALUES(?, ?, ?)",
                (text, now, now),
            )
            row = con.execute(
                "SELECT * FROM entries WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        return self._to_entry(row)

    def latest(self) -> Entry | None:
        with self._conn() as con:
            row = con.execute("SELECT * FROM entries ORDER BY id DESC LIMIT 1").fetchone()
        return self._to_entry(row) if row else None

    def list(self, limit: int = 50) -> list[Entry]:
        with self._conn() as con:
            rows = con.execute(
                """
                SELECT * FROM entries
                ORDER BY pinned DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._to_entry(row) for row in rows]

    def search(self, query: str, limit: int = 50) -> list[Entry]:
        pattern = f"%{query}%"
        with self._conn() as con:
            rows = con.execute(
                """
                SELECT * FROM entries
                WHERE lower(text) LIKE lower(?)
                ORDER BY pinned DESC, id DESC
                LIMIT ?
                """,
                (pattern, limit),
            ).fetchall()
        return [self._to_entry(row) for row in rows]

    def get(self, entry_id: int) -> Entry | None:
        with self._conn() as con:
            row = con.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
        return self._to_entry(row) if row else None

    def update_text(self, entry_id: int, text: str) -> Entry:
        now = _utc_now()
        with self._conn() as con:
            cur = con.execute(
                "UPDATE entries SET text = ?, updated_at = ? WHERE id = ?",
                (text, now, entry_id),
            )
            if cur.rowcount == 0:
                raise KeyError(f"Entry not found: {entry_id}")
            row = con.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
        return self._to_entry(row)

    def set_pinned(self, entry_id: int, pinned: bool) -> Entry:
        now = _utc_now()
        with self._conn() as con:
            cur = con.execute(
                "UPDATE entries SET pinned = ?, updated_at = ? WHERE id = ?",
                (1 if pinned else 0, now, entry_id),
            )
            if cur.rowcount == 0:
                raise KeyError(f"Entry not found: {entry_id}")
            row = con.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
        return self._to_entry(row)

    def update_tags(self, entry_id: int, tags: list[str]) -> Entry:
        now = _utc_now()
        with self._conn() as con:
            cur = con.execute(
                "UPDATE entries SET tags_json = ?, updated_at = ? WHERE id = ?",
                (json.dumps(tags), now, entry_id),
            )
            if cur.rowcount == 0:
                raise KeyError(f"Entry not found: {entry_id}")
            row = con.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
        return self._to_entry(row)

    def delete(self, entry_id: int) -> bool:
        with self._conn() as con:
            cur = con.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        return cur.rowcount > 0

    def export_json(self) -> list[dict]:
        with self._conn() as con:
            rows = con.execute(
                "SELECT * FROM entries ORDER BY id ASC"
            ).fetchall()
        return [
            {
                "id": int(r["id"]),
                "text": r["text"],
                "pinned": bool(r["pinned"]),
                "tags": json.loads(r["tags_json"]),
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    def import_json(self, records: list[dict]) -> int:
        inserted = 0
        with self._conn() as con:
            for record in records:
                text = str(record.get("text", ""))
                if not text:
                    continue
                pinned = 1 if record.get("pinned", False) else 0
                tags = record.get("tags", [])
                if not isinstance(tags, list):
                    tags = []
                created_at = str(record.get("created_at") or _utc_now())
                updated_at = str(record.get("updated_at") or created_at)
                con.execute(
                    """
                    INSERT INTO entries(text, pinned, tags_json, created_at, updated_at)
                    VALUES(?, ?, ?, ?, ?)
                    """,
                    (text, pinned, json.dumps(tags), created_at, updated_at),
                )
                inserted += 1
        return inserted
