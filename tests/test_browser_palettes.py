"""Palettes (thread lists) and Patterns (charts followed stitch by stitch)."""
import json

from conftest import stash


def test_a_palette_is_made_by_hand_and_shows_its_colours(open_page):
    page = open_page(stash("dmc|310"))
    page.click("[data-tab=palettes]")
    page.fill("#pname", "Winter robin")
    page.fill("#ptxt", "dmc 310, dmc 321")
    page.click("#psave")
    assert "Winter robin" in page.inner_text("#pats")
    assert page.locator("#pats .strip i").count() == 2
    assert not page.errors


def test_a_new_pattern_gets_a_palette_without_overwriting_one(open_page):
    page = open_page(stash())
    page.evaluate("window.__newPalette('Robin', ['dmc 310']); window.__newPalette('Robin', ['dmc 321'])")
    saved = json.loads(page.evaluate("window.__collJSON"))["patterns"]
    assert [(p["name"], p["text"]) for p in saved] == [("Robin", "dmc 310"), ("Robin (2)", "dmc 321")]


def test_the_patterns_tab_only_takes_pdfs(open_page):
    page = open_page(stash())
    page.click("[data-tab=pattern]")
    assert page.locator("#p-pattern textarea").count() == 0
    page.click("#ppdf")
    assert json.loads(page.evaluate("window.__chartCmd"))["op"] == "add"


def open_chart(page, grid=True):
    """A 6 x 4 chart: black in the top row, red in the second."""
    cells = [[c, 0, 0] for c in range(6)] + [[c, 1, 1] for c in range(6)]
    info = {"w": 600, "h": 400, "symbols": {"0": "x", "1": "o"},
            "grid": {"x0": 50, "y0": 50, "dx": 100, "dy": 100, "cols": 6, "rows": 4} if grid else None,
            "cells": cells if grid else []}
    meta = {"id": "1", "name": "Robin", "threads": ["dmc 310", "dmc 321"], "pages": [info]}
    page.click("[data-tab=pattern]")
    page.evaluate("m => window.__chart(m, {})", meta)
    page.evaluate("""() => { const c = document.createElement('canvas'); c.width = 600; c.height = 400;
        window.__chartPage('1', 0, c.toDataURL()) }""")
    page.wait_for_function("document.getElementById('ccv').width === 600")


def tap(page, col, row):
    page.locator("#ccv").scroll_into_view_if_needed()
    box = page.locator("#ccv").bounding_box()
    page.mouse.click(box["x"] + (col + 0.5) * box["width"] / 6, box["y"] + (row + 0.5) * box["height"] / 4)


def progress(page):
    return json.loads(page.evaluate("window.__progJSON"))["1"]


def test_stitches_are_marked_counted_and_undone(open_page):
    page = open_page(stash("dmc|310"))
    open_chart(page)
    tap(page, 0, 0)
    tap(page, 2, 3)  # an empty square is not a stitch
    assert progress(page)["done"]["0"] == ["0,0"]
    assert not page.is_visible("#cgridredo") and not page.is_visible("#cgridset")
    assert "1 of 12 stitches done" in page.inner_text("#cstat")
    assert "5 of 6 left" in page.inner_text("#clegend")
    page.click("#cundo")
    assert progress(page)["done"]["0"] == []
    assert not page.errors


def test_picking_a_thread_only_marks_that_thread(open_page):
    page = open_page(stash())
    open_chart(page)
    page.click("#clegend [data-sel='1']")
    tap(page, 0, 0)
    tap(page, 0, 1)
    assert progress(page)["done"]["0"] == ["0,1"]


def test_a_page_with_no_grid_can_be_set_by_hand(open_page):
    page = open_page(stash())
    open_chart(page, grid=False)
    page.fill("#cgcols", "6")
    page.fill("#cgrows", "4")
    page.click("#cgrid")
    tap(page, 0, 0)
    tap(page, 5, 3)
    assert progress(page)["grids"]["0"]["cols"] == 6
    tap(page, 2, 2)
    assert progress(page)["done"]["0"] == ["2,2"]
    assert not page.errors


def test_substitutes_chosen_on_the_palette_are_used_by_the_pattern(open_page):
    page = open_page(stash("dmc|310", "dmc|666"))
    open_chart(page)
    page.click("#cpal")
    assert page.is_visible("#p-palettes") and page.input_value("#ptxt") == "dmc 310, dmc 321"
    assert page.locator("#pres select[data-sub]").count() == 1, "only threads you don't own are offered"
    page.select_option("#pres select[data-sub='dmc|321']", "dmc|666")
    assert progress(page)["subs"] == {"dmc|321": "dmc|666"}
    results = page.inner_text("#pres")
    assert "DMC 666" in results and "Still needed" not in results, "a chosen substitute isn't on the shopping list"
    page.click("#pres [data-back]")
    legend = page.inner_text("#clegend")
    assert "DMC 666" in legend and "Instead of DMC 321" in legend and "not in your stash" not in legend
    page.click("#cpal")
    page.select_option("#pres select[data-sub='dmc|321']", "")
    page.click("#pres [data-back]")
    assert "Instead of" not in page.inner_text("#clegend")
    assert not page.errors


def test_an_ordinary_palette_offers_no_substitute_choices(open_page):
    page = open_page(stash("dmc|666"))
    page.click("[data-tab=palettes]")
    page.fill("#ptxt", "dmc 321")
    page.click("#pgo")
    assert page.locator("#pres select[data-sub]").count() == 0


def test_all_missing_threads_can_be_filled_and_cleared_at_once(open_page):
    page = open_page(stash("dmc|666"))
    open_chart(page)
    page.click("#cpal")
    assert page.is_disabled("#pres [data-subclear]")
    page.click("#pres [data-subfill]")
    assert progress(page)["subs"] == {"dmc|310": "dmc|666", "dmc|321": "dmc|666"}
    assert page.is_disabled("#pres [data-subfill]") and "Still needed" not in page.inner_text("#pres")
    page.click("#pres [data-subclear]")
    assert progress(page)["subs"] == {}
    assert "Still needed" in page.inner_text("#pres")
    assert not page.errors


def test_a_substitute_can_be_typed_in(open_page):
    page = open_page(stash("dmc|310", "dmc|666"))
    open_chart(page)
    page.click("#cpal")
    box = "#pres input[data-subnum='dmc|321']"
    page.fill(box, "nonsense")
    page.press(box, "Enter")
    assert "isn’t a thread number" in page.inner_text("#pres") and not progress(page).get("subs")
    page.fill(box, "700")
    page.press(box, "Enter")
    assert progress(page)["subs"] == {"dmc|321": "dmc|700"}
    assert "Still needed: DMC 700" in page.inner_text("#pres"), "one you don't own goes on the shopping list"
    page.fill("#pres input[data-subnum='dmc|310']", "666")
    page.click("#pres [data-subuse='dmc|310']")
    assert progress(page)["subs"]["dmc|310"] == "dmc|666", "a thread you own can be swapped too"
    page.click("#pres [data-back]")
    legend = page.inner_text("#clegend")
    assert "DMC 700" in legend and "Instead of DMC 310" in legend
    assert not page.errors
