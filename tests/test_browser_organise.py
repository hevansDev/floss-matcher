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
    page.click("[data-tab=pattern]")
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
    page.click("[data-prm=ask]")
    assert "Remove 2 threads (4 skeins)" in page.inner_text("#pres")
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
