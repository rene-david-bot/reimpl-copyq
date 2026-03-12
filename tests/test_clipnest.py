from __future__ import annotations

import json

import pytest

from clipnest.automation import Rule, collapse_spaces, trim_whitespace
from clipnest.manager import ClipNestManager


def make_mgr(tmp_path):
    return ClipNestManager(tmp_path / "clipnest.db")


def test_add_and_list(tmp_path):
    mgr = make_mgr(tmp_path)
    a, inserted = mgr.add_text("alpha")
    assert inserted is True
    b, inserted = mgr.add_text("beta")
    assert inserted is True

    items = mgr.list_items()
    assert [x.id for x in items] == [b.id, a.id]


def test_consecutive_dedupe(tmp_path):
    mgr = make_mgr(tmp_path)
    a, inserted = mgr.add_text("same")
    assert inserted is True
    b, inserted = mgr.add_text("same")
    assert inserted is False
    assert a.id == b.id
    assert len(mgr.list_items()) == 1


def test_dedupe_only_consecutive(tmp_path):
    mgr = make_mgr(tmp_path)
    mgr.add_text("same")
    mgr.add_text("other")
    _, inserted = mgr.add_text("same")
    assert inserted is True
    assert len(mgr.list_items()) == 3


def test_search_case_insensitive(tmp_path):
    mgr = make_mgr(tmp_path)
    mgr.add_text("Hello World")
    mgr.add_text("unrelated")
    found = mgr.search("hello")
    assert len(found) == 1
    assert found[0].text == "Hello World"


def test_pin_ordering(tmp_path):
    mgr = make_mgr(tmp_path)
    a, _ = mgr.add_text("first")
    b, _ = mgr.add_text("second")
    mgr.set_pin(a.id, True)

    listed = mgr.list_items()
    assert listed[0].id == a.id
    assert listed[1].id == b.id


def test_edit_updates_text(tmp_path):
    mgr = make_mgr(tmp_path)
    a, _ = mgr.add_text("before")
    edited = mgr.edit(a.id, "after")
    assert edited.text == "after"


def test_edit_missing_raises(tmp_path):
    mgr = make_mgr(tmp_path)
    with pytest.raises(KeyError):
        mgr.edit(123, "x")


def test_delete_existing_and_missing(tmp_path):
    mgr = make_mgr(tmp_path)
    a, _ = mgr.add_text("gone")
    assert mgr.delete(a.id) is True
    assert mgr.delete(a.id) is False


def test_tags_add_remove(tmp_path):
    mgr = make_mgr(tmp_path)
    a, _ = mgr.add_text("t")
    item = mgr.update_tags(a.id, add=["work", "work", "idea"])
    assert set(item.tags) == {"work", "idea"}

    item = mgr.update_tags(a.id, remove=["work"])
    assert item.tags == ["idea"]


def test_apply_rules_chain(tmp_path):
    mgr = make_mgr(tmp_path)
    rules = [
        Rule(name="trim", transform=trim_whitespace),
        Rule(name="collapse", transform=collapse_spaces),
    ]
    item, _ = mgr.add_text("   hello     world   ", rules)
    assert item.text == "hello world"


def test_export_import_roundtrip(tmp_path):
    mgr = make_mgr(tmp_path)
    a, _ = mgr.add_text("alpha")
    mgr.set_pin(a.id, True)
    mgr.update_tags(a.id, add=["x"])

    path = tmp_path / "backup.json"
    exported = mgr.export_to_file(path)
    assert exported == 1

    new_mgr = ClipNestManager(tmp_path / "other.db")
    imported = new_mgr.import_from_file(path)
    assert imported == 1
    items = new_mgr.list_items()
    assert len(items) == 1
    assert items[0].pinned is True
    assert items[0].tags == ["x"]


def test_import_skips_empty_text_records(tmp_path):
    payload = [
        {"text": "ok"},
        {"text": ""},
        {"pinned": True},
    ]
    file = tmp_path / "in.json"
    file.write_text(json.dumps(payload), encoding="utf-8")

    mgr = make_mgr(tmp_path)
    imported = mgr.import_from_file(file)
    assert imported == 1
    assert len(mgr.list_items()) == 1
