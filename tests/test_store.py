"""The save-file format. A thread you saved must never be lost, changed or reordered by an update."""
import json
import random

import pytest

from conftest import FIXTURES
from floss_matcher.store import EMPTY, normalise


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_original_format_keeps_every_entry_in_order():
    raw = load("original_format.json")
    out = normalise(raw)
    assert [i["k"] for i in out["items"]] == raw  # nothing dropped, deduplicated or reordered
    assert all(i["t"] is None and i["q"] == 1 and i["l"] is None for i in out["items"])
    assert out["v"] == 2


def test_unknown_codes_are_kept():
    keys = [i["k"] for i in normalise(load("v2_with_locations.json"))["items"]]
    assert "dmc|not-a-real-code" in keys


def test_v2_file_is_unchanged_by_loading():
    raw = load("v2_with_locations.json")
    out = normalise(raw)
    assert out["items"] == raw["items"]
    assert out["patterns"] == raw["patterns"]
    for field in ("sort", "cols", "rows", "per", "spare", "nbox", "showde"):
        assert out[field] == raw[field]


def test_normalising_twice_changes_nothing():
    for name in ("original_format.json", "v2_with_locations.json"):
        once = normalise(load(name))
        assert normalise(once) == once


def test_large_shuffled_collection_keeps_order():
    keys = [f"dmc|{n}" for n in range(1, 400)]
    random.Random(7).shuffle(keys)
    assert [i["k"] for i in normalise(keys)["items"]] == keys


@pytest.mark.parametrize("bad", [None, 5, "text", 3.5, True])
def test_garbage_gives_an_empty_collection(bad):
    out = normalise(bad)
    assert out["items"] == [] and out["v"] == 2


def test_empty_is_not_mutated_by_use():
    snapshot = json.dumps(EMPTY, sort_keys=True)
    normalise(None)["items"].append("x")
    normalise({})["items"].append("x")
    assert json.dumps(EMPTY, sort_keys=True) == snapshot


@pytest.mark.parametrize(
    "q, expected",
    [(2, 2), (0, 0), (999, 999), (5000, 999), (-1, 1), (True, 1), ("3", 1), (2.5, 1), (None, 1)],
)
def test_skein_counts_are_sanitised(q, expected):
    out = normalise({"items": [{"k": "dmc|310", "q": q}]})
    assert out["items"][0]["q"] == expected


@pytest.mark.parametrize(
    "loc, expected",
    [
        ({"b": 1, "s": 5}, {"b": 1, "s": 5}),
        ({"b": 0, "s": 5}, None),
        ({"b": 1}, None),
        ({"b": True, "s": 1}, None),
        ({"b": "1", "s": 1}, None),
        ("Box 1", None),
        (None, None),
    ],
)
def test_locations_are_sanitised(loc, expected):
    assert normalise({"items": [{"k": "dmc|310", "l": loc}]})["items"][0]["l"] == expected


def test_extra_keys_on_a_location_are_dropped_but_the_thread_stays():
    out = normalise({"items": [{"k": "dmc|310", "l": {"b": 2, "s": 3, "junk": 1}}]})
    assert out["items"][0]["l"] == {"b": 2, "s": 3}


def test_entries_without_a_key_are_skipped_but_the_rest_survive():
    out = normalise({"items": [{"q": 3}, {"k": 5}, {"k": "dmc|310"}, 7, None]})
    assert [i["k"] for i in out["items"]] == ["dmc|310"]


@pytest.mark.parametrize(
    "field, value, expected",
    [
        ("cols", 0, 6), ("cols", 31, 6), ("cols", 12, 12),
        ("rows", 27, 3), ("rows", 26, 26),
        ("per", 0, 6), ("per", 51, 6), ("per", 10, 10),
        ("nbox", 0, 1), ("nbox", 100, 1), ("nbox", 4, 4),
        ("cols", "6", 6), ("cols", True, 6),
    ],
)
def test_box_geometry_is_kept_in_range(field, value, expected):
    assert normalise({"items": [], field: value})[field] == expected


def test_spare_can_never_use_up_a_whole_compartment():
    out = normalise({"items": [], "per": 4, "spare": 4})
    assert out["spare"] == 0
    assert normalise({"items": [], "per": 4, "spare": 3})["spare"] == 3


def test_saved_patterns_survive_and_broken_ones_are_dropped():
    out = normalise({"items": [], "patterns": [{"name": "A", "text": "dmc 1"}, {"name": 1, "text": "x"}, "junk"]})
    assert [p["name"] for p in out["patterns"]] == ["A"]
    assert out["patterns"][0]["brand"] == "dmc"


def test_sort_defaults_when_missing():
    assert normalise({"items": []})["sort"] == "date-new"
    assert normalise({"items": [], "sort": ""})["sort"] == "date-new"


# --- boxes of different shapes -------------------------------------------------

def test_old_single_shape_file_becomes_that_many_identical_boxes():
    out = normalise({"cols": 4, "rows": 2, "per": 5, "nbox": 3})
    assert out["boxes"] == [{"cols": 4, "rows": 2, "per": 5}] * 3
    assert out["nbox"] == 3


def test_mixed_boxes_are_kept_in_order_and_describe_box_one_in_the_old_fields():
    boxes = [{"cols": 6, "rows": 3, "per": 6}, {"cols": 4, "rows": 4, "per": 3}, {"cols": 6, "rows": 3, "per": 6}]
    out = normalise({"boxes": boxes})
    assert out["boxes"] == boxes
    assert (out["cols"], out["rows"], out["per"], out["nbox"]) == (6, 3, 6, 3)


def test_unreadable_box_takes_the_shape_of_the_one_before_so_numbers_never_shift():
    out = normalise({"boxes": [{"cols": 4, "rows": 4, "per": 3}, {"cols": "x"}, {"cols": 6, "rows": 3, "per": 6}]})
    assert out["boxes"][1] == {"cols": 4, "rows": 4, "per": 3}
    assert out["boxes"][2] == {"cols": 6, "rows": 3, "per": 6}


def test_spare_cannot_exceed_the_smallest_box():
    out = normalise({"boxes": [{"cols": 6, "rows": 3, "per": 6}, {"cols": 2, "rows": 2, "per": 2}], "spare": 3})
    assert out["spare"] == 0
    assert normalise({"boxes": [{"cols": 6, "rows": 3, "per": 6}, {"cols": 2, "rows": 2, "per": 3}], "spare": 2})["spare"] == 2


def test_normalising_mixed_boxes_twice_changes_nothing():
    once = normalise({"boxes": [{"cols": 6, "rows": 3, "per": 6}, {"cols": 4, "rows": 4, "per": 3}], "spare": 1})
    assert normalise(once) == once


def test_box_list_is_capped_at_99():
    assert len(normalise({"boxes": [{"cols": 2, "rows": 2, "per": 2}] * 150})["boxes"]) == 99


# --- the appearance setting ---------------------------------------------------

def test_theme_defaults_to_system_and_keeps_a_valid_choice():
    assert normalise({"v": 2, "items": []})["theme"] == "system"
    for ok in ("system", "light", "dark"):
        assert normalise({"v": 2, "items": [], "theme": ok})["theme"] == ok


def test_a_bad_theme_falls_back_to_system_and_never_touches_the_threads():
    items = [{"k": "dmc|310", "t": 1, "q": 2, "l": None}]
    out = normalise({"v": 2, "items": items, "theme": "purple"})
    assert out["theme"] == "system"
    assert [(i["k"], i["q"]) for i in out["items"]] == [("dmc|310", 2)]


# --- the applied layout is remembered so new threads can be filed ------------------

def test_layout_defaults_to_none_and_keeps_a_valid_one():
    assert normalise({"v": 2, "items": []})["layout"] is None
    good = {"mode": "rainbow", "split": True, "auto": False}
    assert normalise({"v": 2, "items": [], "layout": good})["layout"] == good


def test_a_damaged_layout_is_repaired_or_dropped_and_threads_are_kept():
    items = [{"k": "dmc|310", "t": 1, "q": 1, "l": {"b": 1, "s": 2}}]
    assert normalise({"v": 2, "items": items, "layout": "nonsense"})["layout"] is None
    out = normalise({"v": 2, "items": items, "layout": {"mode": "x"}})
    assert out["layout"] == {"mode": "fam-num", "split": False, "auto": True}
    assert out["items"][0]["l"] == {"b": 1, "s": 2}
