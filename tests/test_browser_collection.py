"""Adding, counting, ordering, importing and exporting the stash."""
import json

import pytest

from conftest import stash
from floss_matcher.store import normalise


def saved(page):
    return json.loads(page.evaluate("window.__collJSON"))


def add(page, text):
    page.click("[data-tab=threads]")
    page.fill("#tin", text)
    page.click("#tadd")
    page.wait_for_timeout(60)


def keys(page):
    return [i["k"] for i in saved(page)["items"]]


def qty(page, k):
    return next(i["q"] for i in saved(page)["items"] if i["k"] == k)


@pytest.fixture
def page(open_page):
    return open_page()


def test_adding_the_same_code_again_adds_a_skein(page):
    add(page, "dmc 310")
    add(page, "dmc 310")
    add(page, "dmc 0310")  # a leading zero is the same thread
    assert keys(page) == ["dmc|310"] and qty(page, "dmc|310") == 3


def test_x_count_adds_that_many_skeins(page):
    add(page, "dmc 444 x3")
    add(page, "dmc 444 x2")
    add(page, "anchor 403 × 4")
    assert qty(page, "dmc|444") == 5 and qty(page, "anchor|403") == 4


def test_skeins_are_capped_at_999(page):
    add(page, "dmc 310 x999")
    add(page, "dmc 310 x5")
    assert qty(page, "dmc|310") == 999


def test_typing_a_code_you_own_moves_it_to_the_newest_end(page):
    add(page, "dmc 310, dmc 321, dmc 444")
    add(page, "dmc 310")
    assert keys(page) == ["dmc|321", "dmc|444", "dmc|310"]
    add(page, "dmc 321, dmc 444")
    assert keys(page) == ["dmc|310", "dmc|321", "dmc|444"], "several codes in one entry end in the order typed"


def test_the_plus_and_minus_buttons_change_the_count_but_not_the_order(page):
    add(page, "dmc 310, dmc 321")
    page.click("#tres [data-q='dmc|310|1']")
    assert qty(page, "dmc|310") == 2 and keys(page) == ["dmc|310", "dmc|321"]
    page.click("#tres [data-q='dmc|310|-1']")
    page.click("#tres [data-q='dmc|310|-1']")
    page.click("#tres [data-q='dmc|310|-1']")
    assert qty(page, "dmc|310") == 0, "a count never goes below zero"
    assert "dmc|310" in keys(page), "a thread at zero skeins stays on the list"


def test_one_bad_code_does_not_stop_the_good_ones(page):
    add(page, "dmc 310, dmc 99999, anchor 403")
    assert keys(page) == ["dmc|310", "anchor|403"]
    assert "dmc 99999" in page.inner_text("#terr")


def test_a_saved_stash_loads_with_counts_dates_and_order_intact(open_page):
    state = {"v": 2, "sort": "date-new", "items": [
        {"k": "dmc|321", "t": 1700000000000, "q": 4, "l": {"b": 1, "s": 3}},
        {"k": "anchor|403", "t": 1700000005000, "q": 2, "l": None},
        {"k": "dmc|666", "t": None, "q": 1, "l": None}]}
    page = open_page(state)
    assert saved(page)["items"] == normalise(state)["items"] == state["items"]
    assert page.evaluate("st.coll") == ["dmc|321", "anchor|403", "dmc|666"]


def test_what_the_page_saves_is_read_back_unchanged_by_the_python_side(open_page):
    """The JavaScript writes the save file and Python reads it next launch: they must agree."""
    page = open_page(stash("dmc|310", "dmc|321"))
    add(page, "dmc 444 x2, anchor 335, madeira 101, cosmo 351, dmc 321")
    page.evaluate("showDE = false")
    out = saved(page)
    assert normalise(out) == out


def test_csv_export_lists_every_thread_once_with_the_right_columns(open_page):
    page = open_page(stash("dmc|310", "anchor|403", "madeira|0101", qty={"dmc|310": 3}))
    page.click("[data-tab=threads]")
    page.click("#texp")
    page.wait_for_timeout(80)
    csv = page.evaluate("window.__csv")
    rows = page.evaluate("t => parseCSV(t)", csv)
    assert rows[0][:5] == ["Brand", "Number", "Name", "Hex", "Skeins"]
    body = {(r[0], r[1]): r for r in rows[1:] if r}
    assert set(body) == {("DMC", "310"), ("Anchor", "403"), ("Madeira", "0101")}
    assert body[("DMC", "310")][4] == "3"
    assert body[("Anchor", "403")][-1] == "310", "an Anchor row names its DMC equivalent"
    assert csv.startswith("Brand,") and "\r\n" in csv


def test_csv_parser_handles_quotes_commas_and_line_breaks(open_page):
    page = open_page()
    got = page.evaluate("t => parseCSV(t)", 'a,"b,c","d ""e""",f\r\n1,"two\nlines",3,\n')
    assert got[0] == ["a", "b,c", 'd "e"', "f"]
    assert got[1] == ["1", "two\nlines", "3", ""]


def test_csv_round_trip_restores_threads_skeins_and_places(open_page):
    state = stash("dmc|310", "anchor|403", "madeira|0101", "cosmo|351", qty={"dmc|310": 3, "cosmo|351": 2})
    state["items"][0]["l"] = {"b": 1, "s": 4}
    first = open_page(state)
    first.click("[data-tab=threads]")
    first.click("#texp")
    first.wait_for_timeout(80)
    csv = first.evaluate("window.__csv")

    second = open_page()
    second.evaluate("t => window.__importCSV(t)", csv)
    second.wait_for_timeout(120)
    restored = {i["k"]: i for i in saved(second)["items"]}
    assert set(restored) == {"dmc|310", "anchor|403", "madeira|0101", "cosmo|351"}
    assert restored["dmc|310"]["q"] == 3 and restored["cosmo|351"]["q"] == 2
    assert restored["dmc|310"]["l"] == {"b": 1, "s": 4}


def test_importing_skips_threads_you_have_and_reports_bad_rows(open_page):
    page = open_page(stash("dmc|310", qty={"dmc|310": 2}))
    csv = "Brand,Number,Skeins\r\nDMC,310,5\r\nDMC,321,1\r\nDMC,99999,1\r\nNobrand,1,1\r\n"
    page.evaluate("t => window.__importCSV(t)", csv)
    page.wait_for_timeout(120)
    items = {i["k"]: i for i in saved(page)["items"]}
    assert items["dmc|310"]["q"] == 2, "importing never changes a thread you already have"
    assert "dmc|321" in items and "dmc|99999" not in items
    page.click("[data-tab=threads]")
    assert page.is_visible("#texpmsg") or page.is_visible("#texpmsg2")
