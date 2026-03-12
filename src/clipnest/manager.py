from __future__ import annotations

from pathlib import Path

from .automation import Rule, apply_rules
from .models import Entry
from .storage import ClipStore


class ClipNestManager:
    def __init__(self, db_path: str | Path):
        self.store = ClipStore(db_path)

    def add_text(self, text: str, rules: list[Rule] | None = None) -> tuple[Entry, bool]:
        processed = apply_rules(text, rules or [])
        latest = self.store.latest()
        if latest and latest.text == processed:
            return latest, False
        entry = self.store.add(processed)
        return entry, True

    def list_items(self, limit: int = 50) -> list[Entry]:
        return self.store.list(limit)

    def search(self, query: str, limit: int = 50) -> list[Entry]:
        return self.store.search(query=query, limit=limit)

    def edit(self, entry_id: int, text: str) -> Entry:
        return self.store.update_text(entry_id, text)

    def delete(self, entry_id: int) -> bool:
        return self.store.delete(entry_id)

    def set_pin(self, entry_id: int, pinned: bool) -> Entry:
        return self.store.set_pinned(entry_id, pinned)

    def update_tags(
        self,
        entry_id: int,
        add: list[str] | None = None,
        remove: list[str] | None = None,
    ) -> Entry:
        existing = self.store.get(entry_id)
        if not existing:
            raise KeyError(f"Entry not found: {entry_id}")

        add_set = {t.strip() for t in (add or []) if t.strip()}
        remove_set = {t.strip() for t in (remove or []) if t.strip()}
        merged = [t for t in existing.tags if t not in remove_set]
        for tag in sorted(add_set):
            if tag not in merged:
                merged.append(tag)
        return self.store.update_tags(entry_id, merged)

    def export_to_file(self, path: str | Path) -> int:
        import json

        data = self.store.export_json()
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return len(data)

    def import_from_file(self, path: str | Path) -> int:
        import json

        records = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise ValueError("Import file must contain a list of records")
        return self.store.import_json(records)
