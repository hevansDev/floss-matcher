"""Box layouts, applying and undoing them, and checking a pattern against the stash."""
import json
import re

import pytest

from conftest import DATA, stash


def saved(page):
    return json.loads(page.evaluate("window.__collJSON"))


def many_threads(n=40):
    step = len(DATA["dmc"]) // n
    return [f"dmc|{row[0]}" for row in DATA["dmc"][::step][:n]]


def set_boxes(page, nbox=1, cols=6, rows=3, per=6, spare=0, split=True, mode="fam-num"):
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('boxmenu').open = true")
    for id_, v in (("bnbox", nbox), ("bcols", cols), ("brows", rows), ("bper", per), ("bspare", spare)):
        page.fill(f"#{id_}", str(v))
        page.dispatch_event(f"#{id_}", "input")
        page.dispatch_event(f"#{id_}", "change")
    page.set_checked("#bsplit", split)
    page.select_option("#bmode", mode)


def apply_layout(page):
    page.click("#bplan")
    page.click("text=Apply this layout…")
    page.click("text=Yes, overwrite and apply")
    page.wait_for_timeout(100)


@pytest.mark.parametrize("split", [True, False])
@pytest.mark.parametrize("mode", ["fam-num", "rainbow", "brand-num"])
def test_every_thread_gets_its_own_place_inside_the_boxes(open_page, mode, split):
    keys = many_threads(40)
    page = open_page(stash(*keys))
    set_boxes(page, nbox=9, cols=3, rows=2, per=4, spare=1, split=split, mode=mode)
    apply_layout(page)
    locs = {i["k"]: i["l"] for i in saved(page)["items"]}
    assert set(locs) == set(keys) and all(locs.values()), "every thread must be placed"
    assert len({(l["b"], l["s"]) for l in locs.values()}) == len(keys), "no two threads share a place"
    for l in locs.values():
        comp, pos = divmod(l["s"] - 1, 4)
        assert pos + 1 <= 3, "the spare bobbin in each compartment stays empty"
        assert comp < 3 * 2, "a place must be inside the box"
        assert 1 <= l["b"] <= 9


def test_colour_families_are_kept_apart_when_asked(open_page):
    page = open_page(stash(*many_threads(40)))
    set_boxes(page, nbox=5, cols=6, rows=3, per=6, split=True)
    page.click("#bplan")
    comps = page.evaluate("plan().comps.map(c => [...new Set(c.items.map(x => x.fam))])")
    assert all(len(f) == 1 for f in comps), "one colour family per compartment"


def test_a_layout_that_does_not_fit_says_so(open_page):
    page = open_page(stash(*many_threads(40)))
    set_boxes(page, nbox=1, cols=2, rows=2, per=3)
    page.click("#bplan")
    assert "Won’t fit in 1 box" in page.inner_text("#bplanout")
    assert page.evaluate("plan().over") > 0


def test_a_layout_that_fits_says_so(open_page):
    page = open_page(stash(*many_threads(10)))
    set_boxes(page, nbox=2, cols=6, rows=3, per=6)
    page.click("#bplan")
    out = page.inner_text("#bplanout")
    assert "Fits in your 2 boxes" in out and "Won’t fit" not in out


def test_applying_asks_first_and_warns_about_overwriting(open_page):
    state = stash(*many_threads(6))
    state["items"][0]["l"] = {"b": 1, "s": 9}
    state["items"][1]["l"] = {"b": 1, "s": 10}
    page = open_page(state)
    set_boxes(page)
    page.click("#bplan")
    before = saved(page)["items"]
    page.click("text=Apply this layout…")
    text = page.inner_text("#bplanout")
    assert "Are you sure?" in text and "overwrite the existing location data for 2 threads" in text
    assert saved(page)["items"] == before, "nothing changes until you confirm"
    page.click("#bplanout >> text=Cancel")
    assert saved(page)["items"] == before


def test_the_warning_does_not_cry_wolf_when_nothing_would_be_overwritten(open_page):
    page = open_page(stash(*many_threads(6)))
    set_boxes(page)
    page.click("#bplan")
    page.click("text=Apply this layout…")
    assert "overwrite" not in page.inner_text("#bplanout").split("Locations you entered")[0]


def test_undo_restores_every_previous_place_exactly(open_page):
    state = stash(*many_threads(12))
    state["items"][0]["l"] = {"b": 2, "s": 17}
    state["items"][5]["l"] = {"b": 1, "s": 3}
    page = open_page(state)
    before = saved(page)["items"]
    set_boxes(page)
    apply_layout(page)
    assert saved(page)["items"] != before
    page.click("text=Undo layout")
    page.wait_for_timeout(100)
    assert saved(page)["items"] == before


def test_applying_a_layout_never_changes_counts_dates_or_order(open_page):
    keys = many_threads(15)
    state = stash(*keys, qty={keys[2]: 4, keys[7]: 2})
    page = open_page(state)
    before = saved(page)["items"]
    set_boxes(page)
    apply_layout(page)
    after = saved(page)["items"]
    assert [i["k"] for i in after] == [i["k"] for i in before]
    assert [(i["q"], i["t"]) for i in after] == [(i["q"], i["t"]) for i in before]


def test_hovering_a_colour_names_the_thread(open_page):
    page = open_page(stash("dmc|310", "dmc|321"))
    set_boxes(page)
    page.click("#bplan")
    seg = page.locator("#bplanout b[data-tip]").first
    tip = seg.get_attribute("data-tip")
    assert re.match(r"^[A-Z]\d+ · #\d+ · DMC \w+", tip), tip
    seg.click()
    assert page.inner_text("#bplanout .bxcap") == tip


def test_the_location_filter_and_sort_follow_the_layout(open_page):
    page = open_page(stash(*many_threads(20)))
    set_boxes(page, nbox=2, cols=3, rows=2, per=4)
    apply_layout(page)
    order = page.evaluate("[...document.querySelectorAll('#tres [data-loc], #tres .row')].length")
    assert order >= 20
    assert page.evaluate("st.sort") == "loc"


# ---- checking a pattern against the stash -------------------------------------------------

def run_pattern(page, text, brand="dmc", threshold=None):
    page.click("[data-tab=palettes]")
    page.select_option("#pbr", brand)
    if threshold:
        page.select_option("#pthr", threshold)
    page.fill("#ptxt", text)
    page.click("#pgo")
    page.wait_for_timeout(120)
    return page.inner_text("#pres")


def test_pattern_threads_you_own_are_exact_and_unrelated_ones_are_flagged(open_page):
    page = open_page(stash("dmc|310"))
    out = run_pattern(page, "dmc 310, dmc B5200, dmc 3865")
    assert "1 exact · 0 same colour · 0 close · 2 no close match" in out
    assert "DMC B5200" in out.split("NO CLOSE MATCH")[1].upper().replace("DMC B5200", "DMC B5200")


def test_a_thread_at_zero_skeins_is_not_offered(open_page):
    page = open_page(stash("dmc|310", qty={"dmc|310": 0}))
    out = run_pattern(page, "dmc 310")
    assert "1 no close match" in out and "Nothing in My stash yet" in out


def test_an_identical_colour_in_another_brand_counts_as_the_same_colour(open_page):
    page = open_page()
    pair = page.evaluate("""(() => { for (const a of T) { for (const b of T) {
        if (a.b !== b.b && dE(a.lab, b.lab) < 1) return [a.b + '|' + a.c, b.b, b.c]; } } return null })()""")
    assert pair, "the data should hold the same colour in two brands"
    page = open_page(stash(pair[0]))
    out = run_pattern(page, f"{pair[1]} {pair[2]}", brand=pair[1])
    assert "1 same colour" in out


def test_the_close_setting_widens_what_counts_as_a_substitute(open_page):
    page = open_page(stash("dmc|321"))
    # a thread whose distance from DMC 321 lies between the strict (3) and loose (10) settings
    mid = page.evaluate("""(() => { const a = find('dmc','321');
        const t = T.find(t => { const d = dE(a.lab, t.lab); return t.b === 'dmc' && d > 3.5 && d < 9 });
        return t && t.c })()""")
    assert mid
    strict = run_pattern(page, f"dmc {mid}", threshold="3")
    loose = run_pattern(page, f"dmc {mid}", threshold="10")
    assert "1 no close match" in strict
    assert "1 close" in loose and "0 no close match" not in strict


def test_a_pull_list_follows_box_order_and_missing_numbers_are_reported(open_page):
    state = stash("dmc|310", "dmc|321", "dmc|444")
    state["items"][0]["l"] = {"b": 1, "s": 9}
    state["items"][1]["l"] = {"b": 1, "s": 2}
    state["items"][2]["l"] = {"b": 2, "s": 1}
    page = open_page(state)
    out = run_pattern(page, "dmc 444, dmc 310, dmc 321, dmc 99999")
    pull = out[out.index("Pull from"):out.index("Still needed") if "Still needed" in out else None]
    assert pull.index("DMC 321") < pull.index("DMC 310") < pull.index("DMC 444")
    assert "99999" in out


def test_removing_a_patterns_threads_takes_only_those_and_undo_brings_them_back(open_page):
    state = stash("dmc|310", "dmc|321", "dmc|444", qty={"dmc|321": 3})
    state["items"][1]["l"] = {"b": 1, "s": 5}
    page = open_page(state)
    before = saved(page)["items"]
    run_pattern(page, "dmc 310, dmc 321, dmc 666")
    page.evaluate("document.getElementById('takedet').open = true")
    page.click("[data-prm=ask]")
    assert "Take 2 threads (4 skeins) out of My stash" in page.inner_text("#pres")
    assert saved(page)["items"] == before, "nothing is removed until you confirm"
    page.click("[data-prm=yes]")
    assert [i["k"] for i in saved(page)["items"]] == ["dmc|444"]
    page.click("[data-pundo]")
    page.wait_for_timeout(100)
    assert saved(page)["items"] == before


def test_compare_ranks_closest_first_and_reports_what_it_could_not_read(open_page):
    page = open_page()
    page.click("[data-tab=match]")
    page.fill("#code", "321")
    page.dispatch_event("#code", "input")
    page.click("[data-tab=compare]")
    page.fill("#cin", "#b02040, dmc 321, anchor 19, dmc 3801, nonsense")
    page.click("#cadd")
    page.wait_for_timeout(120)
    labels = page.evaluate("[...document.querySelectorAll('#cres .row .t b')].map(b => b.textContent)")
    assert labels[0].startswith("DMC 321") and "closest" in labels[0]
    ds = page.evaluate("st.cands.map(c => dE(lab(st.hex), lab(c.h))).sort((a, b) => a - b)")
    shown = page.evaluate("[...document.querySelectorAll('#cres .row .tag')].length")
    assert shown == 4 and ds == sorted(ds)
    assert "nonsense" in page.inner_text("#cerr")


# --- boxes of different shapes -------------------------------------------------

MIXED = [{"cols": 3, "rows": 2, "per": 4}, {"cols": 2, "rows": 2, "per": 3}]


def mixed_state(keys):
    st = stash(*keys)
    st["boxes"] = MIXED
    return st


def test_saved_mixed_boxes_load_as_two_types(open_page):
    page = open_page(mixed_state(many_threads(10)))
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('boxmenu').open = true")
    assert page.input_value("#bcols") == "3" and page.input_value("#bt1c") == "2"
    assert saved(page)["boxes"] == MIXED


def test_adding_a_type_and_removing_it_again(open_page):
    page = open_page(stash(*many_threads(5)))
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('boxmenu').open = true")
    page.click("#baddtype")
    page.fill("#bt1c", "2"); page.dispatch_event("#bt1c", "change")
    assert len(saved(page)["boxes"]) == 2 and saved(page)["boxes"][1]["cols"] == 2
    page.click("[data-trm='1']")
    assert len(saved(page)["boxes"]) == 1 and page.locator("#bt1c").count() == 0


def test_layout_fills_each_box_to_its_own_size(open_page):
    keys = many_threads(40)
    page = open_page(mixed_state(keys))
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('boxmenu').open = true")
    page.set_checked("#bsplit", False)
    apply_layout(page)
    items = saved(page)["items"]
    seen = set()
    for it in items:
        b, s = it["l"]["b"], it["l"]["s"]
        g = MIXED[min(b, len(MIXED)) - 1]
        assert 1 <= s <= g["cols"] * g["rows"] * g["per"], (b, s)
        assert (b, s) not in seen
        seen.add((b, s))
    boxes = {it["l"]["b"] for it in items}
    assert boxes == set(range(1, max(boxes) + 1))
    # box 1 holds 3x2 compartments of 4 bobbins, box 2 holds 2x2 of 3
    assert sum(1 for it in items if it["l"]["b"] == 1) == 24
    assert sum(1 for it in items if it["l"]["b"] == 2) == 12


def test_location_text_uses_the_boxs_own_grid(open_page):
    st = mixed_state(["dmc|310", "dmc|321"])
    st["items"][0]["l"] = {"b": 2, "s": 4}   # box 2: 3 per compartment -> compartment 2 (A2), position 1
    st["items"][1]["l"] = {"b": 1, "s": 5}   # box 1: 4 per compartment -> compartment 2 (A2), position 1
    page = open_page(st)
    assert page.evaluate("locText('dmc|310')") == "Box 2 · A2 · #1"
    assert page.evaluate("locText('dmc|321')") == "Box 1 · A2 · #1"


def test_editing_a_location_is_checked_against_that_box(open_page):
    page = open_page(mixed_state(["dmc|310"]))
    ok = page.evaluate("parseLoc(2,'B2',3)")          # box 2 is 2 across, 2 down, 3 per
    assert ok == {"b": 2, "s": (1 * 2 + 1) * 3 + 3}
    assert page.evaluate("parseLoc(2,'A3',1)") is None   # only 2 across in box 2
    assert page.evaluate("parseLoc(2,'A1',4)") is None   # only 3 per compartment in box 2
    assert page.evaluate("parseLoc(1,'A3',4)") is not None  # fine in box 1
    assert page.evaluate("parseLoc(0,'A1',1)") is None


def test_csv_export_and_import_keep_mixed_box_locations(open_page):
    st = mixed_state(["dmc|310", "dmc|321"])
    st["items"][0]["l"] = {"b": 2, "s": 7}
    st["items"][1]["l"] = {"b": 1, "s": 10}
    page = open_page(st)
    csv = page.evaluate("buildCSV()")
    assert "Box 2 · B1 · #1" in csv or "Box 2 · A3" in csv or "Box 2" in csv
    rows = [r.split(",") for r in csv.strip().split("\r\n")]
    head = rows[0]
    b_i, c_i, p_i = head.index("Box"), head.index("Compartment"), head.index("Position")
    for r in rows[1:]:
        if r[1] == "310":
            assert (r[b_i], r[c_i], r[p_i]) == ("2", "B1", "1")
            assert page.evaluate("parseLoc(2,'B1',1)") == {"b": 2, "s": 7}
        if r[1] == "321":
            assert (r[b_i], r[c_i], r[p_i]) == ("1", "A3", "2")
            assert page.evaluate("parseLoc(1,'A3',2)") == {"b": 1, "s": 10}


def test_a_box_beyond_the_ones_you_own_reuses_the_last_shape(open_page):
    page = open_page(mixed_state(["dmc|310"]))
    assert page.evaluate("boxOf(7)") == MIXED[1]
    assert page.evaluate("capacity(7)") == 2 * 2 * 3


# --- the box map of the current stash -----------------------------------------------

def placed_state():
    keys = ["dmc|310", "dmc|321", "dmc|666", "dmc|3865", "dmc|797", "dmc|typo-missing"]
    st = mixed_state(keys)
    st["items"][0]["l"] = {"b": 1, "s": 1}      # box 1: A1 #1
    st["items"][1]["l"] = {"b": 1, "s": 2}      # box 1: A1 #2
    st["items"][2]["l"] = {"b": 1, "s": 5}      # box 1: A2 #1
    st["items"][3]["l"] = {"b": 2, "s": 4}      # box 2 (3 per compartment): A2 #1
    st["items"][4]["l"] = None                  # owned but not filed anywhere
    return st


def open_map(page):
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('mapmenu').open = true")
    page.wait_for_timeout(50)


def test_map_shows_every_filed_thread_where_it_lives(open_page):
    page = open_page(placed_state())
    open_map(page)
    tips = page.eval_on_selector_all("#mapout .stk b[data-tip]", "els => els.map(e => e.dataset.tip)")
    assert len(tips) == 4
    assert any("A1 · #1 · DMC 310" in t for t in tips)
    assert any("A2 · #1 · DMC 3865" in t for t in tips)
    # box 1 is 3x2 with 4 per compartment, box 2 is 2x2 with 3 per compartment
    assert page.locator("#mapout .bx").count() == 2
    assert page.locator("#mapout .bx").nth(0).locator(".bxc").count() == 6
    assert page.locator("#mapout .bx").nth(1).locator(".bxc").count() == 4


def test_map_is_closed_until_asked_and_costs_nothing_meanwhile(open_page):
    page = open_page(placed_state())
    page.click("[data-tab=threads]")
    assert page.evaluate("document.getElementById('mapmenu').open") is False
    assert page.locator("#mapout .bx").count() == 0


def test_searching_lights_up_the_matching_thread_and_softens_the_rest(open_page):
    page = open_page(placed_state())
    open_map(page)
    page.fill("#tfind", "310")
    assert page.locator("#mapout .stk b.hl").count() == 1
    assert page.locator("#mapout .stk b.dim").count() == 3
    assert page.locator("#mapout .bxc.hit").count() == 1
    assert "DMC 310" in page.inner_text("#mapout .src") and "Box 1 · A1 · #1" in page.inner_text("#mapout .src")
    assert "1 found" in page.inner_text("#mapsum")
    page.fill("#tfind", "")
    assert page.locator("#mapout .stk b.hl").count() == 0 and page.locator("#mapout .stk b.dim").count() == 0
    assert page.inner_text("#mapsum").strip() == ""


def test_search_by_location_lights_up_everything_in_that_place(open_page):
    page = open_page(placed_state())
    open_map(page)
    page.fill("#tfind", "box 1 · a1")
    assert page.locator("#mapout .stk b.hl").count() == 2


def test_search_for_an_unfiled_thread_says_so_instead_of_lighting_anything(open_page):
    page = open_page(placed_state())
    open_map(page)
    page.fill("#tfind", "797")
    assert page.locator("#mapout .stk b.hl").count() == 0
    text = page.inner_text("#mapout .src")
    assert "None of the threads matching" in text and "no location yet" in text
    assert "none placed" in page.inner_text("#mapsum")


def test_map_redraws_when_a_location_changes(open_page):
    page = open_page(placed_state())
    open_map(page)
    page.evaluate("st.loc['dmc|797'] = {b: 2, s: 9}; saveColl()")
    assert page.locator("#mapout .stk b[data-tip]").count() == 5
    page.evaluate("delete st.loc['dmc|310']; saveColl()")
    assert page.locator("#mapout .stk b[data-tip]").count() == 4


def test_map_with_no_locations_explains_how_to_get_one(open_page):
    page = open_page(stash("dmc|310"))
    open_map(page)
    assert "No locations yet" in page.inner_text("#mapout")


def test_tapping_a_colour_on_the_map_names_the_thread(open_page):
    page = open_page(placed_state())
    open_map(page)
    page.locator("#mapout .stk b[data-tip]").first.click(force=True)
    assert "DMC" in page.inner_text("#mapout .bxcap")


def test_map_has_no_errors_and_does_not_scroll_sideways_on_a_small_phone(open_page):
    page = open_page(placed_state(), width=320, height=640)
    open_map(page)
    page.fill("#tfind", "dmc")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert page.errors == []


# --- taking threads out: a tick box per thread ------------------------------

def _open_takeout(page):
    page.evaluate("document.getElementById('takedet').open = true")


def test_takeout_list_is_collapsed_and_only_exact_matches_start_ticked(open_page):
    # 310 is owned exactly; 3799 is not owned but 3685 (a close shade) is.
    page = open_page(stash("dmc|310", "dmc|3685"))
    run_pattern(page, "dmc 310, dmc 3685, dmc 3799")
    assert page.evaluate("document.getElementById('takedet').open") is False
    _open_takeout(page)
    boxes = page.evaluate("[...document.querySelectorAll('[data-take]')].map(b => [b.dataset.take, b.checked])")
    ticked = {k for k, on in boxes if on}
    assert ticked == {"dmc|310", "dmc|3685"}  # both are exact: the pattern's own threads
    assert page.inner_text("#takesum").startswith(f"{len(ticked)} of {len(boxes)} ticked")


def test_a_substitute_is_listed_but_starts_unticked_and_can_be_taken_out(open_page):
    # DMC 02 is not owned, but DMC 415 (about 3 ΔE away) is, so it is offered as a substitute.
    page = open_page(stash("dmc|415", "dmc|310"))
    out = run_pattern(page, "dmc 02, dmc 310")
    assert "close" in out.lower() or "same colour" in out.lower()
    _open_takeout(page)
    boxes = dict(page.evaluate("[...document.querySelectorAll('[data-take]')].map(b => [b.dataset.take, b.checked])"))
    assert boxes == {"dmc|310": True, "dmc|415": False}
    assert "Close to" in page.inner_text("[data-take='dmc|415'] >> xpath=ancestor::label") or "Same colour" in page.inner_text("[data-take='dmc|415'] >> xpath=ancestor::label")
    page.check("[data-take='dmc|415']")
    page.click("[data-prm=ask]")
    page.click("[data-prm=yes]")
    assert saved(page)["items"] == []


def test_ticking_unticking_and_the_button_follow_the_selection(open_page):
    page = open_page(stash("dmc|310", "dmc|444", qty={"dmc|444": 3}))
    run_pattern(page, "dmc 310, dmc 444")
    _open_takeout(page)
    page.uncheck("[data-take='dmc|310']")
    assert page.inner_text("#takesum").startswith("1 of 2 ticked")
    page.click("[data-prm=ask]")
    text = page.inner_text("#pres")
    assert "Take 1 thread (3 skeins) out of My stash" in text
    page.click("[data-prm=yes]")
    assert [i["k"] for i in saved(page)["items"]] == ["dmc|310"]
    page.click("[data-pundo]")
    assert sorted(i["k"] for i in saved(page)["items"]) == ["dmc|310", "dmc|444"]
    assert {i["k"]: i["q"] for i in saved(page)["items"]}["dmc|444"] == 3


def test_unticking_everything_disables_the_button_and_untick_all_works(open_page):
    page = open_page(stash("dmc|310", "dmc|444"))
    run_pattern(page, "dmc 310, dmc 444")
    _open_takeout(page)
    page.click("[data-take-none]")
    assert page.is_disabled("#takeask")
    assert "Tick the threads to take out" in page.inner_text("#takeask")
    page.click("[data-take-all]")
    assert not page.is_disabled("#takeask")
    assert page.inner_text("#takesum").startswith("2 of 2 ticked")


def test_the_selection_survives_the_list_being_redrawn_and_the_list_stays_open(open_page):
    page = open_page(stash("dmc|310", "dmc|444"))
    run_pattern(page, "dmc 310, dmc 444")
    _open_takeout(page)
    page.uncheck("[data-take='dmc|444']")
    page.click("#pgo")  # re-run the same pattern
    page.wait_for_timeout(120)
    assert page.evaluate("document.getElementById('takedet').open") is True
    assert page.evaluate("document.querySelector(\"[data-take='dmc|444']\").checked") is False
    assert page.evaluate("document.querySelector(\"[data-take='dmc|310']\").checked") is True


def test_a_thread_not_ticked_is_never_taken_out_and_the_list_has_labelled_boxes(open_page):
    page = open_page(stash("dmc|310", "dmc|444"))
    run_pattern(page, "dmc 310, dmc 444")
    _open_takeout(page)
    page.uncheck("[data-take='dmc|310']")
    page.uncheck("[data-take='dmc|444']")
    page.click("[data-take-all]")
    page.uncheck("[data-take='dmc|310']")
    page.click("[data-prm=ask]")
    page.click("[data-prm=yes]")
    assert [i["k"] for i in saved(page)["items"]] == ["dmc|310"]
    # every tick box sits inside a label, so it has a name and a big tap area
    assert page.evaluate("[...document.querySelectorAll('[data-take]')].every(b => b.closest('label') && b.closest('label').innerText.trim().length > 0)")


def test_threads_with_no_close_match_list_the_nearest_thread_unticked(open_page):
    # DMC 310 (black) has nothing close in a stash of one yellow thread, so 444 is offered as the nearest.
    page = open_page(stash("dmc|444"))
    out = run_pattern(page, "dmc 310")
    assert "no close match" in out.lower()
    _open_takeout(page)
    boxes = dict(page.evaluate("[...document.querySelectorAll('[data-take]')].map(b => [b.dataset.take, b.checked])"))
    assert boxes == {"dmc|444": False}
    label = page.inner_text("[data-take='dmc|444'] >> xpath=ancestor::label")
    assert "No close match for DMC 310" in label and "nearest you own" in label
    assert page.is_disabled("#takeask")
    page.check("[data-take='dmc|444']")
    page.click("[data-prm=ask]")
    page.click("[data-prm=yes]")
    assert saved(page)["items"] == []


def test_an_empty_stash_has_no_takeout_list(open_page):
    page = open_page(stash())
    run_pattern(page, "dmc 310")
    assert page.query_selector("#takedet") is None


# --- new threads are filed using the layout you applied --------------------------------

def _stash_with_layout(page_opener, n=12, **boxes):
    keys = many_threads(n)
    page = page_opener(stash(*keys))
    set_boxes(page, **boxes)
    apply_layout(page)
    return page, keys


def _add(page, text):
    page.click("[data-tab=threads]")
    page.fill("#tin", text)
    page.click("#tadd")
    page.wait_for_timeout(120)


def _locs(page):
    return {i["k"]: i["l"] for i in saved(page)["items"]}


def test_a_new_thread_is_filed_beside_its_neighbour_without_moving_anything(open_page):
    page, keys = _stash_with_layout(open_page, 12, nbox=2, cols=3, rows=2, per=4, spare=1)
    before = _locs(page)
    newcomer = next(f"dmc|{r[0]}" for r in DATA["dmc"] if f"dmc|{r[0]}" not in keys and r[0].isdigit())
    _add(page, "dmc " + newcomer.split("|")[1])
    after = _locs(page)
    assert after[newcomer] is not None
    assert {k: v for k, v in after.items() if k != newcomer} == before, "nothing already filed may move"
    assert len({(l["b"], l["s"]) for l in after.values()}) == len(after), "no two threads share a place"
    assert "Placed" in page.inner_text("#tnote")


def test_without_an_applied_layout_new_threads_still_have_no_location(open_page):
    page = open_page(stash("dmc|310"))
    _add(page, "dmc 321")
    assert _locs(page)["dmc|321"] is None
    assert page.inner_text("#tnote") == ""
    assert page.is_disabled("#bauto")


def test_turning_automatic_filing_off_leaves_new_threads_unplaced(open_page):
    page, _ = _stash_with_layout(open_page, 8, nbox=2, cols=3, rows=2, per=4, spare=1)
    page.evaluate("document.getElementById('boxmenu').open = true")
    page.uncheck("#bauto")
    _add(page, "dmc 321")
    assert _locs(page)["dmc|321"] is None
    assert saved(page)["layout"]["auto"] is False


def test_a_full_set_of_boxes_says_so_instead_of_overwriting(open_page):
    # one box of 2x1 compartments holding 2 bobbins each = 4 places, all used by 4 threads
    page, keys = _stash_with_layout(open_page, 4, nbox=1, cols=2, rows=1, per=2, spare=0, split=False)
    before = _locs(page)
    _add(page, "dmc 321")
    assert _locs(page)["dmc|321"] is None
    assert "No room left" in page.inner_text("#tnote")
    assert {k: v for k, v in _locs(page).items() if k != "dmc|321"} == before


def test_adding_the_same_thread_again_does_not_refile_it(open_page):
    page, keys = _stash_with_layout(open_page, 8, nbox=2, cols=3, rows=2, per=4, spare=1)
    before = _locs(page)
    _add(page, keys[0].replace("dmc|", "dmc ") + " x2")
    assert _locs(page) == before


def test_starring_on_search_files_the_thread_too(open_page):
    page, keys = _stash_with_layout(open_page, 8, nbox=2, cols=3, rows=2, per=4, spare=1)
    page.click("[data-tab=match]")
    page.fill("#code", "310")
    page.dispatch_event("#code", "input")
    page.wait_for_timeout(200)
    star = page.locator("[data-own]", has_text="☆").first
    assert star.count() == 1
    key = star.get_attribute("data-own")
    star.click()
    assert _locs(page).get(key), f"{key} should have been filed"


def test_undoing_the_layout_stops_automatic_filing(open_page):
    page, _ = _stash_with_layout(open_page, 8, nbox=2, cols=3, rows=2, per=4, spare=1)
    assert saved(page)["layout"] == {"mode": "fam-num", "split": True, "auto": True}
    page.evaluate("document.getElementById('boxmenu').open = true")
    page.click("text=Undo layout")
    assert saved(page)["layout"] is None
    _add(page, "dmc 321")
    assert _locs(page)["dmc|321"] is None


def test_the_applied_layout_survives_a_reload_and_still_files_new_threads(open_page):
    page, _ = _stash_with_layout(open_page, 8, nbox=2, cols=3, rows=2, per=4, spare=1)
    again = open_page(saved(page))
    _add(again, "dmc 321")
    assert _locs(again)["dmc|321"] is not None
