"""Export and remove-all sit at the top of My stash, and removing everything asks first and can be undone."""
import json

import pytest

from conftest import DATA, stash


def saved(page):
    return json.loads(page.evaluate("window.__collJSON"))["items"]


def many(n=60):
    return stash(*[f"dmc|{r[0]}" for r in DATA["dmc"][:n]])


@pytest.mark.parametrize("width", [320, 390, 1280])
def test_export_and_remove_all_are_reachable_without_scrolling(open_page, width):
    page = open_page(many(), width=width, height=700)
    page.click("[data-tab=threads]")
    for sel in ("#texp", "#tclr"):
        box = page.locator(sel).bounding_box()
        assert box and 0 <= box["y"] and box["y"] + box["height"] <= 700, f"{sel} is below the fold"
    first_thread = page.locator("#tres .row").first.bounding_box()["y"]
    assert page.locator("#texp").bounding_box()["y"] < first_thread, "the controls come before the thread list"
    assert page.locator("#tclr").bounding_box()["y"] < first_thread


def test_the_controls_are_hidden_when_there_is_nothing_to_export_or_remove(open_page):
    page = open_page()
    page.click("[data-tab=threads]")
    assert not page.is_visible("#texp") and not page.is_visible("#tclr")


def test_remove_all_asks_first_and_cancel_changes_nothing(open_page):
    page = open_page(many(12))
    page.click("[data-tab=threads]")
    before = saved(page)
    page.click("#tclr")
    assert page.is_visible("#tclrask") and "Remove all 12 threads" in page.inner_text("#tclrask")
    assert saved(page) == before, "nothing is removed by the first tap"
    page.click("#tclrno")
    assert not page.is_visible("#tclrask") and saved(page) == before


def test_remove_all_then_undo_restores_everything_exactly(open_page):
    state = many(12)
    state["items"][0]["q"] = 4
    state["items"][1]["l"] = {"b": 2, "s": 7}
    page = open_page(state)
    page.click("[data-tab=threads]")
    before = saved(page)
    page.click("#tclr")
    page.click("#tclryes")
    assert saved(page) == []
    assert page.is_visible("#tclrundo"), "an Undo is offered straight away"
    page.click("#tclrundobtn")
    assert saved(page) == before


def test_the_export_button_still_works_from_the_top(open_page):
    page = open_page(many(5))
    page.click("[data-tab=threads]")
    page.click("#texp")
    page.wait_for_timeout(80)
    assert page.evaluate("window.__csv").startswith("Brand,Number")


def test_the_buttons_are_big_enough_and_named(open_page):
    page = open_page(many(5))
    page.click("[data-tab=threads]")
    for sel in ("#texp", "#tclr"):
        box = page.locator(sel).bounding_box()
        assert box["height"] >= 43.5 and page.locator(sel).inner_text().strip()


def test_storage_wording_is_what_stitchers_say(open_page):
    page = open_page(many(5))
    page.click("[data-tab=threads]")
    options = page.locator("#tsort option").all_inner_texts()
    assert not any("slot" in o.lower() for o in options), options
    assert any("compartment" in o.lower() for o in options)
