from __future__ import annotations

import argparse
import os
from pathlib import Path

from .automation import Rule, collapse_spaces, trim_whitespace
from .manager import ClipNestManager


def default_db_path() -> Path:
    root = Path(os.environ.get("CLIPNEST_HOME", Path.home() / ".clipnest"))
    return root / "clipnest.db"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="clipnest", description="ClipNest CLI")
    parser.add_argument("--db", default=str(default_db_path()), help="Path to SQLite DB")

    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Add text entry")
    p_add.add_argument("text")
    p_add.add_argument("--trim", action="store_true")
    p_add.add_argument("--collapse-spaces", action="store_true")

    p_list = sub.add_parser("list", help="List items")
    p_list.add_argument("--limit", type=int, default=20)

    p_search = sub.add_parser("search", help="Search items")
    p_search.add_argument("query")
    p_search.add_argument("--limit", type=int, default=20)

    p_edit = sub.add_parser("edit", help="Edit item text")
    p_edit.add_argument("id", type=int)
    p_edit.add_argument("text")

    p_delete = sub.add_parser("delete", help="Delete item")
    p_delete.add_argument("id", type=int)

    p_pin = sub.add_parser("pin", help="Pin item")
    p_pin.add_argument("id", type=int)

    p_unpin = sub.add_parser("unpin", help="Unpin item")
    p_unpin.add_argument("id", type=int)

    p_tag = sub.add_parser("tag", help="Add/remove tags")
    p_tag.add_argument("id", type=int)
    p_tag.add_argument("--add", action="append", default=[])
    p_tag.add_argument("--remove", action="append", default=[])

    p_export = sub.add_parser("export", help="Export JSON")
    p_export.add_argument("path")

    p_import = sub.add_parser("import", help="Import JSON")
    p_import.add_argument("path")

    return parser


def _render(items) -> None:
    for item in items:
        pin = "📌" if item.pinned else " "
        tags = f" tags={','.join(item.tags)}" if item.tags else ""
        print(f"[{item.id:03d}] {pin} {item.text}{tags}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    mgr = ClipNestManager(args.db)

    if args.command == "add":
        rules: list[Rule] = []
        if args.trim:
            rules.append(Rule(name="trim", transform=trim_whitespace))
        if args.collapse_spaces:
            rules.append(Rule(name="collapse-spaces", transform=collapse_spaces))
        entry, inserted = mgr.add_text(args.text, rules)
        status = "added" if inserted else "deduped"
        print(f"{status}: id={entry.id}")
        return 0

    if args.command == "list":
        _render(mgr.list_items(limit=max(1, args.limit)))
        return 0

    if args.command == "search":
        _render(mgr.search(args.query, limit=max(1, args.limit)))
        return 0

    if args.command == "edit":
        item = mgr.edit(args.id, args.text)
        print(f"updated: id={item.id}")
        return 0

    if args.command == "delete":
        ok = mgr.delete(args.id)
        print("deleted" if ok else "not-found")
        return 0 if ok else 1

    if args.command == "pin":
        item = mgr.set_pin(args.id, True)
        print(f"pinned: id={item.id}")
        return 0

    if args.command == "unpin":
        item = mgr.set_pin(args.id, False)
        print(f"unpinned: id={item.id}")
        return 0

    if args.command == "tag":
        item = mgr.update_tags(args.id, add=args.add, remove=args.remove)
        print(f"tags: id={item.id} -> {','.join(item.tags)}")
        return 0

    if args.command == "export":
        count = mgr.export_to_file(args.path)
        print(f"exported: {count}")
        return 0

    if args.command == "import":
        count = mgr.import_from_file(args.path)
        print(f"imported: {count}")
        return 0

    raise RuntimeError(f"Unhandled command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
