# ClipNest (Clean-Room Reimplementation Inspired by CopyQ)

ClipNest is a **from-scratch educational clipboard history core**.
It implements a focused subset of clipboard-manager behavior:

- persistent history of copied text snippets,
- fast search,
- pinning and tagging,
- simple automation rules for text cleanup,
- command-line workflow.

This project intentionally avoids copying source code, file layout, or naming from CopyQ.

## Why this scope?

CopyQ is a full desktop application with deep GUI, scripting, and system-integration features.
This reimplementation focuses on a portable core suitable for learning and extension.

## Features in this release

- Add text entries to persistent history (SQLite)
- Prevent immediate duplicate spam (consecutive dedupe)
- List history with pinned-first ordering
- Case-insensitive search
- Edit and delete entries
- Add/remove tags
- Pin/unpin items
- Export/import entries as JSON
- Optional transform rules (trim whitespace, collapse spaces)

## Out of scope (v0.1.0)

- Native GUI / tray integration
- Real-time OS clipboard monitoring daemon
- Global keyboard shortcuts
- Rich MIME payloads (images, HTML, custom formats)
- Plugin ecosystem and full scripting runtime

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
clipnest add "Hello world"
clipnest list
```

## CLI examples

```bash
clipnest add " first   line   " --trim --collapse-spaces
clipnest tag 1 --add work --add note
clipnest pin 1
clipnest search hello
clipnest edit 1 "Hello clean room"
clipnest export backup.json
clipnest import backup.json
```

## Development

Run tests:

```bash
pip install -e .[dev]
pytest -q
```

## License

MIT (see `LICENSE`).

## Clean room notice

See `CLEAN_ROOM_NOTICE.md`.
