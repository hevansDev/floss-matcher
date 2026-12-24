"""Layout, accessibility and wording, checked on the rendered page at phone, small-phone and desktop widths."""
import json
import re

import pytest

from conftest import DATA, stash

TABS = ["match", "threads", "pattern", "palettes", "compare", "sources"]
WIDTHS = [320, 375, 1280]


def busy_state():
    """A stash with a layout applied, so every screen has real content to lay out."""
    keys = [f"dmc|{r[0]}" for r in DATA["dmc"][::9][:40]] + ["anchor|403", "madeira|0101", "cosmo|351"]
    state = stash(*keys, qty={keys[0]: 3})
    for n, item in enumerate(state["items"]):
        item["l"] = {"b": 1 + n // 18, "s": n % 18 * 6 + 1}
    return state


def fill_every_screen(page):
    page.click("[data-tab=match]")
    page.fill("#code", "321")
    page.dispatch_event("#code", "input")
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('boxmenu').open = true")
    page.click("#bplan")
    page.click("[data-tab=palettes]")
    page.fill("#ptxt", "dmc 310, dmc 321, dmc 3799, dmc 3866, anchor 19, dmc 99999")
    page.click("#pgo")
    page.click("[data-tab=compare]")
    page.fill("#cin", "#b02040, dmc 321, anchor 19, cosmo 351, nonsense")
    page.click("#cadd")
    page.wait_for_timeout(150)


@pytest.fixture(params=WIDTHS, ids=lambda w: f"{w}px")
def page(request, open_page):
    pg = open_page(busy_state(), width=request.param, height=800)
    fill_every_screen(pg)
    return pg


def visible(page, selector):
    return page.evaluate(
        """sel => [...document.querySelectorAll(sel)].filter(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
           return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' }).length""",
        selector,
    )


def test_no_screen_scrolls_sideways_and_nothing_is_cut_off(page):
    width = page.viewport_size["width"]
    for tab in TABS:
        page.click(f"[data-tab={tab}]")
        page.wait_for_timeout(60)
        wide = page.evaluate(
            """() => { const w = document.documentElement.clientWidth, bad = [];
               for (const e of document.querySelectorAll('main *, header *')) {
                 const r = e.getBoundingClientRect(), s = getComputedStyle(e);
                 if (r.width && s.visibility !== 'hidden' && s.display !== 'none' && (r.right > w + 1 || r.left < -1)
                     && !e.closest('[hidden]') && !e.closest('details:not([open])')) bad.push(e.tagName + '.' + e.className + ' ' + Math.round(r.right)); }
               return {scroll: document.documentElement.scrollWidth, w, bad: bad.slice(0, 5)} }"""
        )
        assert wide["scroll"] <= wide["w"] + 1, f"{tab} at {width}px scrolls sideways: {wide}"
        assert not wide["bad"], f"{tab} at {width}px has content outside the screen: {wide['bad']}"


def test_there_are_no_console_errors_on_any_screen(page):
    for tab in TABS:
        page.click(f"[data-tab={tab}]")
    assert page.errors == []


def test_every_button_field_and_link_has_a_name(page):
    for tab in TABS:
        page.click(f"[data-tab={tab}]")
        page.wait_for_timeout(40)
        unnamed = page.evaluate(
            """() => [...document.querySelectorAll('button, input, select, textarea, a, [role=button], [role=tab]')]
              .filter(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
                 return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && e.type !== 'hidden' })
              .filter(e => { const l = e.labels && e.labels.length ? [...e.labels].map(x => x.textContent).join('') : '';
                 const name = (e.getAttribute('aria-label') || '') + (e.getAttribute('aria-labelledby') ? 'x' : '') + l
                              + (e.textContent || '').trim() + (e.getAttribute('title') || '');
                 return !name.trim() })
              .map(e => e.outerHTML.slice(0, 90))"""
        )
        assert unnamed == [], f"{tab}: unnamed controls {unnamed[:3]}"


def test_tap_targets_are_at_least_44_pixels(page):
    small = []
    for tab in TABS:
        page.click(f"[data-tab={tab}]")
        page.wait_for_timeout(40)
        small += page.evaluate(
            """() => [...document.querySelectorAll('button, [role=button], [role=tab], select, input:not([type=checkbox]):not([type=hidden]), .helpq')]
              .filter(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
                 return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('details:not([open])') })
              .filter(e => { const r = e.getBoundingClientRect(); return r.width < 43.5 || r.height < 43.5 })
              .map(e => (e.getAttribute('aria-label') || e.textContent || e.tagName).trim().slice(0, 30) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height))"""
        )
    assert small == [], f"targets smaller than 44px: {small[:6]}"


CONTRAST_JS = """() => {
  const parse = c => { const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(',').map(parseFloat); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1} };
  const lum = ({r, g, b}) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4) }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b) };
  const bg = el => { let e = el; const layers = []; while (e) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break } e = e.parentElement }
    let base = {r: 255, g: 255, b: 255}; for (const c of layers.reverse()) base = {r: c.r * c.a + base.r * (1 - c.a), g: c.g * c.a + base.g * (1 - c.a), b: c.b * c.a + base.b * (1 - c.a)}; return base };
  const bad = [];
  for (const el of document.querySelectorAll('main *, header *, nav *')) {
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (!r.width || !r.height || s.visibility === 'hidden' || s.display === 'none' || el.closest('[hidden]') || el.closest('details:not([open])') || el.disabled) continue;
    const fg = parse(s.color); if (!fg) continue;
    const back = bg(el), a = fg.a, mix = {r: fg.r * a + back.r * (1 - a), g: fg.g * a + back.g * (1 - a), b: fg.b * a + back.b * (1 - a)};
    const L1 = lum(mix), L2 = lum(back), ratio = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05);
    const size = parseFloat(s.fontSize), bold = parseInt(s.fontWeight, 10) >= 700, large = size >= 24 || (size >= 18.66 && bold);
    if (ratio < (large ? 3 : 4.5)) bad.push(el.tagName + '.' + el.className + ' "' + el.textContent.trim().slice(0, 24) + '" ' + ratio.toFixed(2));
  }
  return bad }"""


def test_text_has_enough_contrast(page):
    problems = []
    for tab in TABS:
        page.click(f"[data-tab={tab}]")
        page.wait_for_timeout(40)
        problems += [f"{tab}: {p}" for p in page.evaluate(CONTRAST_JS)]
    assert problems == [], problems[:8]


def test_text_is_never_smaller_than_12_pixels(page):
    tiny = []
    for tab in TABS:
        page.click(f"[data-tab={tab}]")
        page.wait_for_timeout(40)
        tiny += page.evaluate(
            """() => [...document.querySelectorAll('main *, header *, nav *')].filter(el => {
                 const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()); if (!own) return false;
                 const r = el.getBoundingClientRect(), s = getComputedStyle(el);
                 return r.width && s.display !== 'none' && s.visibility !== 'hidden' && !el.closest('details:not([open])') && !el.closest('[hidden]') && parseFloat(s.fontSize) < 12 })
               .map(e => e.tagName + '.' + e.className + ' ' + getComputedStyle(e).fontSize)"""
        )
    assert tiny == [], tiny[:6]


def test_the_page_can_be_zoomed(page):
    meta = page.evaluate("document.querySelector('meta[name=viewport]').content")
    assert "user-scalable=no" not in meta and "maximum-scale=1" not in meta.replace(" ", "")


def test_the_screens_and_regions_are_labelled_for_screen_readers(open_page):
    page = open_page(busy_state())
    assert page.get_attribute("[role=tablist]", "aria-label")
    assert page.locator("[role=tab]").count() == 6
    assert page.locator("[role=main], main").count() >= 1
    assert page.locator("[role=tab][aria-selected=true]").count() == 1


def test_the_tabs_work_from_the_keyboard(open_page):
    page = open_page(busy_state())
    page.focus("[data-tab=threads]")
    page.keyboard.press("Enter")
    assert page.get_attribute("[data-tab=threads]", "aria-selected") == "true"
    assert page.is_visible("#p-threads") and not page.is_visible("#p-match")
    page.focus("[data-tab=palettes]")
    page.keyboard.press("Space")
    assert page.is_visible("#p-palettes")


def test_a_visible_focus_ring_shows_when_tabbing(open_page):
    page = open_page(busy_state())
    page.keyboard.press("Tab")
    page.keyboard.press("Tab")
    outline = page.evaluate("(() => { const s = getComputedStyle(document.activeElement); return [s.outlineStyle, parseFloat(s.outlineWidth)] })()")
    assert outline[0] != "none" and outline[1] >= 2


def test_help_buttons_open_and_close_their_text_and_say_so(open_page):
    page = open_page(busy_state())
    buttons = page.locator(".helpq")
    assert buttons.count() >= 1
    first = buttons.first
    target = first.get_attribute("aria-controls")
    assert not page.is_visible(f"#{target}")
    assert first.get_attribute("aria-expanded") == "false"
    first.click()
    assert page.is_visible(f"#{target}") and first.get_attribute("aria-expanded") == "true"
    first.click()
    assert not page.is_visible(f"#{target}") and first.get_attribute("aria-expanded") == "false"


@pytest.mark.parametrize("width", [320, 390, 1280])
def test_a_hint_floats_over_the_page_without_moving_anything(open_page, width):
    page = open_page(busy_state(), width=width, height=700)
    layout = "() => [...document.querySelectorAll('#p-match *')].filter(e => !e.closest('.helptxt') && e.getBoundingClientRect().width).map(e => { const r = e.getBoundingClientRect(); return [e.tagName, Math.round(r.top + scrollY), Math.round(r.left), Math.round(r.height)].join() })"
    before = page.evaluate(layout)
    btn = page.locator("#p-match .helpq")
    btn.click()
    pop = page.locator("#h-match")
    assert pop.is_visible()
    assert pop.evaluate("e => getComputedStyle(e).position") == "fixed"
    after = page.evaluate(layout)
    moved = [(a, b) for a, b in zip(before, after) if a != b and "BUTTON" not in a]
    assert not moved, f"opening a hint moved the page: {moved[:3]}"
    box = pop.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= width + 0.5, "the pop-up must fit across the screen"
    assert box["y"] >= 0 and box["y"] + box["height"] <= 700 + 0.5, "the pop-up must fit down the screen"


def test_a_hint_closes_with_escape_outside_taps_and_its_close_button(open_page):
    page = open_page(busy_state())
    btn = page.locator("#p-match .helpq")
    btn.click()
    page.keyboard.press("Escape")
    assert not page.is_visible("#h-match") and page.evaluate("document.activeElement === document.querySelector('#p-match .helpq')")
    btn.click()
    page.mouse.click(5, 5)
    assert not page.is_visible("#h-match")
    btn.click()
    page.click("#h-match .helpclose")
    assert not page.is_visible("#h-match")


def test_only_one_hint_is_open_at_a_time_and_text_inside_can_be_selected(open_page):
    page = open_page(busy_state())
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('boxmenu').open = true")
    buttons = page.locator("#p-threads .helpq")
    assert buttons.count() >= 2
    buttons.nth(0).click()
    first = buttons.nth(0).get_attribute("aria-controls")
    buttons.nth(1).click()
    assert not page.is_visible(f"#{first}")
    assert page.locator("#p-threads .helptxt:visible").count() == 1
    page.click("#p-threads .helptxt:visible")
    assert page.locator("#p-threads .helptxt:visible").count() == 1, "tapping the text must not dismiss it"


def test_every_hint_has_a_close_button_and_is_reachable_by_keyboard(open_page):
    page = open_page(busy_state())
    page.evaluate("document.getElementById('boxmenu').open = true")
    for tab in TABS:
        page.click(f"[data-tab={tab}]")
        for i in range(page.locator(f"#p-{tab} .helpq").count()):
            b = page.locator(f"#p-{tab} .helpq").nth(i)
            b.focus()
            page.keyboard.press("Enter")
            target = b.get_attribute("aria-controls")
            assert page.is_visible(f"#{target}"), (tab, target)
            assert page.locator(f"#{target} .helpclose").count() == 1
            page.keyboard.press("Escape")
            assert not page.is_visible(f"#{target}")


def test_the_hex_field_has_a_pop_up_colour_picker_that_stays_in_step(open_page):
    page = open_page(busy_state())
    pick = page.locator("#hexpick")
    assert pick.get_attribute("type") == "color" and pick.get_attribute("aria-label")
    box = pick.bounding_box()
    assert box["width"] >= 43.5 and box["height"] >= 43.5
    assert pick.evaluate("e => e.value") == "#a10c39", "it starts on the colour being matched"
    # choosing a colour in the picker becomes the target, shown in the hex box
    pick.evaluate("e => { e.value = '#336699'; e.dispatchEvent(new Event('input', {bubbles: true})) }")
    assert page.input_value("#hexin") == "#336699"
    assert page.evaluate("st.hex") == "#336699" and page.evaluate("st.src") is None
    assert "#336699" in page.inner_text("#tgt1").lower()
    # typing a hex moves the picker too, and choosing a thread moves it to that thread's colour
    page.fill("#hexin", "#00aa44")
    page.dispatch_event("#hexin", "input")
    assert pick.evaluate("e => e.value") == "#00aa44"
    page.fill("#code", "321")
    page.dispatch_event("#code", "input")
    assert pick.evaluate("e => e.value") == page.evaluate("st.hex")


# ---- wording -------------------------------------------------------------------------------

# DMC and Madeira shade names are the makers' own words ("Pewter Gray"), so lists of threads are not scanned.
SHADE_LISTS = "#res, #tres, #cres, #pres, #bplanout, #tgt1, #tgt2, #codes"
BANNED = ["color", "colors", "organize", "favorite", "center", "My threads", "my threads", "charted", "either company", "this Mac", "Close means"]


def test_the_interface_uses_british_spelling_and_stitcher_terms(open_page):
    page = open_page(busy_state())
    for tab in TABS:
        page.click(f"[data-tab={tab}]")
        text = page.evaluate(
            """sel => { const keep = [...document.querySelectorAll(sel)]; const clone = document.body.cloneNode(true);
               clone.querySelectorAll(sel).forEach(e => e.remove()); clone.querySelectorAll('script, style').forEach(e => e.remove());
               return clone.textContent.replace(/colors\\.json/g, '') }""",
            SHADE_LISTS,
        )
        for word in BANNED:
            import re
            assert not re.search(rf"\b{re.escape(word)}\b", text), f"{tab}: found '{word}'"


def test_the_scoring_number_is_hidden_until_asked_for(open_page):
    page = open_page(busy_state())
    page.fill("#code", "321")
    page.dispatch_event("#code", "input")
    assert "ΔE" not in page.inner_text("#res")
    page.click("[data-tab=sources]")
    page.check("#showde")
    page.click("[data-tab=match]")
    assert "ΔE" in page.inner_text("#res")


def test_each_match_shows_the_target_beside_the_match_with_a_word(open_page):
    page = open_page(busy_state())
    page.fill("#code", "321")
    page.dispatch_event("#code", "input")
    rows = page.locator("#res .row")
    assert rows.count() > 5
    first = rows.first
    assert first.locator(".pair i").count() == 2
    assert first.locator(".tag").inner_text() in {"Identical", "Near match", "Very close", "Close", "Similar", "Different"}
    assert "Target on the left" in first.locator(".pair").get_attribute("aria-label")


# --- desktop layout -------------------------------------------------------------

def test_wide_windows_get_a_side_menu_and_narrow_ones_keep_the_bottom_bar(open_page):
    wide = open_page(stash("dmc|310"), width=1280, height=800)
    box = wide.evaluate("(() => { const r = document.querySelector('.bar-tab').getBoundingClientRect(); return {l: r.left, w: r.width, h: r.height} })()")
    assert box["l"] == 0 and 180 <= box["w"] <= 260 and box["h"] > 400
    narrow = open_page(stash("dmc|310"), width=390, height=844)
    nb = narrow.evaluate("(() => { const r = document.querySelector('.bar-tab').getBoundingClientRect(); return {w: r.width, h: r.height, top: r.top} })()")
    assert nb["w"] >= 380 and nb["h"] < 80 and nb["top"] > 700


def test_wide_windows_show_match_results_in_columns(open_page):
    page = open_page(stash("dmc|310"), width=1440, height=900)
    xs = page.evaluate("[...document.querySelectorAll('#res .row')].slice(0, 6).map(r => Math.round(r.getBoundingClientRect().left))")
    assert len(set(xs)) >= 2, xs


def test_content_is_not_hidden_under_the_header_on_desktop(open_page):
    page = open_page(stash("dmc|310"), width=1280, height=800)
    head = page.evaluate("document.querySelector('.bar-nav').getBoundingClientRect().bottom")
    first = page.evaluate("document.querySelector('#p-match').getBoundingClientRect().top")
    assert first >= head - 1


def test_phones_hide_csv_import_and_export_because_they_cannot_open_file_dialogs(browser, tmp_path):
    from floss_matcher.page import build_page
    from floss_matcher.store import normalise
    path = tmp_path / "phone.html"
    path.write_text(build_page(normalise(stash("dmc|310")), mobile=True), encoding="utf-8")
    page = browser.new_page(viewport={"width": 390, "height": 844})
    try:
        page.goto(path.as_uri())
        page.click("[data-tab=threads]")
        assert not page.locator("#texp").is_visible() and not page.locator("#timp").is_visible()
        assert "desktop app" in page.inner_text("#texpmsg")
        assert page.locator("#tclr").is_visible()
    finally:
        page.close()


def test_desktop_build_still_shows_csv_import_and_export(open_page):
    page = open_page(stash("dmc|310"))
    page.click("[data-tab=threads]")
    assert page.locator("#texp").is_visible() and page.locator("#timp").is_visible()


# --- dark mode follows the operating system ----------------------------------------

@pytest.fixture(params=[375, 1280], ids=lambda w: f"dark-{w}px")
def dark_page(request, open_page):
    pg = open_page(busy_state(), width=request.param, height=800, scheme="dark")
    fill_every_screen(pg)
    return pg


def brightness(page, selector, prop="backgroundColor"):
    rgb = page.evaluate("([s, p]) => getComputedStyle(document.querySelector(s))[p]", [selector, prop])
    r, g, b = [float(x) for x in rgb[rgb.index("(") + 1 : rgb.index(")")].split(",")[:3]]
    return (r + g + b) / 3


def test_dark_setting_gives_a_dark_page_and_light_setting_stays_light(open_page):
    dark = open_page(stash("dmc|310"), scheme="dark")
    light = open_page(stash("dmc|310"), scheme="light")
    assert brightness(dark, "body") < 40 and brightness(dark, "body", "color") > 200
    assert brightness(light, "body") > 200 and brightness(light, "body", "color") < 60


def test_dark_mode_darkens_every_screen_not_just_the_background(dark_page):
    for tab in TABS:
        dark_page.click(f"[data-tab={tab}]")
        dark_page.wait_for_timeout(40)
        light_bits = dark_page.evaluate(
            """() => [...document.querySelectorAll('.page.on, .page.on .row, .page.on .src, .page.on .pad, .page.on select, .page.on input[type=text], .page.on input[type=search], .page.on textarea, .page.on .submenu, .page.on .submenu > summary')]
                 .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !e.closest('[hidden]') })
                 .filter(e => { const m = getComputedStyle(e).backgroundColor.match(/[\\d.]+/g).map(Number); return (m.length < 4 || m[3] > 0) && (m[0] + m[1] + m[2]) / 3 > 120 })
                 .map(e => e.tagName + '.' + e.className).slice(0, 5)"""
        )
        assert light_bits == [], f"{tab}: still light in dark mode: {light_bits}"


def test_text_has_enough_contrast_in_dark_mode(dark_page):
    problems = []
    for tab in TABS:
        dark_page.click(f"[data-tab={tab}]")
        dark_page.wait_for_timeout(40)
        problems += [f"{tab}: {p}" for p in dark_page.evaluate(CONTRAST_JS)]
    assert problems == [], problems[:8]


def test_dark_mode_has_no_console_errors_and_hints_and_box_map_still_work(open_page):
    page = open_page(busy_state(), scheme="dark")
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('mapmenu').open = true")
    page.fill("#tfind", "310")
    assert page.locator("#mapout .stk b.hl").count() >= 1
    page.click("#p-threads .helpq >> nth=0")
    assert brightness(page, ".helptxt:not([hidden])") < 90
    assert page.errors == []


def test_colour_swatches_keep_their_real_colours_in_dark_mode(open_page):
    page = open_page(stash("dmc|310"), scheme="dark")
    colours = page.evaluate("[...document.querySelectorAll('#res .pair i')].slice(0, 2).map(e => getComputedStyle(e).backgroundColor)")
    assert len(colours) == 2 and all(c.startswith("rgb") for c in colours)


# --- tab names, About link, map jumps and back to top -------------------------------

def long_placed_state(n=40):
    keys = [f"dmc|{r[0]}" for r in DATA["dmc"][::10][:n]]
    state = stash(*keys)
    for i, item in enumerate(state["items"]):
        item["l"] = {"b": 1, "s": i + 1}
    return state, keys


def test_tabs_are_called_search_my_stash_patterns_palettes_compare_and_about(open_page):
    page = open_page(stash("dmc|310"))
    labels = page.eval_on_selector_all(".tab-label", "els => els.map(e => e.textContent.trim())")
    assert labels == ["Search", "My stash", "Patterns", "Palettes", "Compare", "About"]
    for tab, title in zip(TABS, labels):
        page.click(f"[data-tab={tab}]")
        assert page.inner_text("#ttl").strip() == title


def test_about_links_to_the_project_on_github(open_page):
    page = open_page(stash("dmc|310"))
    page.click("[data-tab=sources]")
    link = page.get_by_role("link", name="View on GitHub")
    assert link.get_attribute("href") == "https://github.com/hevansDev/floss-matcher"
    assert link.is_visible()


def test_clicking_a_colour_on_the_map_takes_you_to_it_in_the_list(open_page):
    state, keys = long_placed_state()
    page = open_page(state, width=390, height=600)
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('mapmenu').open = true")
    target = keys[-1]
    page.locator(f"#mapout [data-k='{target}']").click(force=True)
    page.wait_for_timeout(900)
    row = page.locator(f"#tres [data-row='{target}']")
    assert "flash" in row.get_attribute("class")
    top = row.evaluate("e => e.getBoundingClientRect().top")
    assert 0 <= top <= 600, top
    assert page.evaluate("document.querySelector('.content').scrollTop") > 0


def test_a_colour_hidden_by_the_search_is_still_found_when_clicked(open_page):
    state, keys = long_placed_state()
    page = open_page(state, width=390, height=600)
    page.click("[data-tab=threads]")
    page.evaluate("document.getElementById('mapmenu').open = true")
    page.fill("#tfind", keys[0].split("|")[1])
    assert page.locator(f"#tres [data-row='{keys[5]}']").count() == 0
    page.locator(f"#mapout [data-k='{keys[5]}']").click(force=True)
    page.wait_for_timeout(900)
    assert page.locator(f"#tres [data-row='{keys[5]}']").count() == 1
    assert page.input_value("#tfind") == ""


def test_back_to_top_appears_when_scrolled_and_takes_you_back(open_page):
    state, _ = long_placed_state()
    page = open_page(state, width=390, height=600)
    page.click("[data-tab=threads]")
    assert page.locator("#totop").is_hidden()
    page.evaluate("document.querySelector('.content').scrollTop = 1500")
    page.wait_for_timeout(150)
    assert page.locator("#totop").is_visible()
    box = page.locator("#totop").bounding_box()
    assert box["width"] >= 44 and box["height"] >= 44
    assert box["y"] + box["height"] <= 600 - 49, "it must sit above the tab bar"
    page.click("#totop")
    page.wait_for_timeout(900)
    assert page.evaluate("document.querySelector('.content').scrollTop") == 0
    assert page.locator("#totop").is_hidden()


def test_back_to_top_can_be_used_from_the_keyboard(open_page):
    state, _ = long_placed_state()
    page = open_page(state, width=390, height=600)
    page.click("[data-tab=threads]")
    page.evaluate("document.querySelector('.content').scrollTop = 1500")
    page.wait_for_timeout(150)
    page.focus("#totop")
    page.keyboard.press("Enter")
    page.wait_for_timeout(900)
    assert page.evaluate("document.querySelector('.content').scrollTop") == 0


# --- appearance setting: system, light or dark ---------------------------------

def _bg(page):
    return page.evaluate("getComputedStyle(document.body).backgroundColor")


def _is_dark(rgb):
    nums = [int(n) for n in re.findall(r"\d+", rgb)[:3]]
    return sum(nums) / 3 < 60


def test_appearance_and_delta_e_are_at_the_top_of_about(open_page):
    page = open_page()
    page.click("[data-tab=sources]")
    ys = page.evaluate("""() => ({theme: document.getElementById('theme').getBoundingClientRect().top,
        de: document.getElementById('showde').getBoundingClientRect().top,
        licence: [...document.querySelectorAll('#p-sources .hd')].find(h => h.textContent.trim() === 'Licence').getBoundingClientRect().top})""")
    assert ys["theme"] < ys["licence"] and ys["de"] < ys["licence"]
    assert page.locator("#theme").bounding_box()["height"] >= 44
    assert page.eval_on_selector_all("#theme option", "o => o.map(x => x.value)") == ["system", "light", "dark"]
    assert page.locator("label[for=theme]").count() == 1


def test_system_follows_the_device_light_and_dark(open_page):
    assert not _is_dark(_bg(open_page(scheme="light")))
    assert _is_dark(_bg(open_page(scheme="dark")))


def test_choosing_dark_overrides_a_light_device_and_light_overrides_a_dark_one(open_page):
    page = open_page(scheme="light")
    page.click("[data-tab=sources]")
    page.select_option("#theme", "dark")
    assert _is_dark(_bg(page))
    assert page.evaluate("document.documentElement.dataset.theme") == "dark"
    dark = open_page(scheme="dark")
    dark.click("[data-tab=sources]")
    dark.select_option("#theme", "light")
    assert not _is_dark(_bg(dark))
    dark.select_option("#theme", "system")
    assert _is_dark(_bg(dark))
    assert dark.evaluate("document.documentElement.dataset.theme") is None


def test_the_chosen_appearance_is_saved_and_restored(open_page):
    page = open_page(scheme="light")
    page.click("[data-tab=sources]")
    page.select_option("#theme", "dark")
    state = json.loads(page.evaluate("window.__collJSON"))
    assert state["theme"] == "dark"
    again = open_page(state, scheme="light")
    assert _is_dark(_bg(again))
    again.click("[data-tab=sources]")
    assert again.input_value("#theme") == "dark"


def test_every_screen_is_readable_when_dark_is_forced_on_a_light_device(open_page):
    page = open_page({"v": 2, "items": [], "theme": "dark"}, scheme="light")
    for tab in ("match", "threads", "pattern", "palettes", "compare", "sources"):
        page.click(f"[data-tab={tab}]")
        assert _is_dark(page.evaluate("getComputedStyle(document.querySelector('.content')).backgroundColor")), tab
    low = page.evaluate(CONTRAST_JS)
    assert not low, low[:3]
    assert not page.errors


# --- search and entry boxes: left-aligned, and the cursor stays put ----------------------

BOXES = [("match", "#code"), ("match", "#hexin"), ("threads", "#tfind"), ("threads", "#tin"),
         ("palettes", "#ptxt"), ("compare", "#cin")]


@pytest.mark.parametrize("tab,sel", BOXES)
def test_text_in_every_search_and_entry_box_starts_on_the_left(open_page, tab, sel):
    page = open_page(stash("dmc|310"))
    page.click(f"[data-tab={tab}]")
    align = page.evaluate("s => getComputedStyle(document.querySelector(s)).textAlign", sel)
    assert align in ("left", "start"), (sel, align)


@pytest.mark.parametrize("tab,sel,text", [("match", "#code", "321"), ("match", "#hexin", "#336699"),
                                          ("threads", "#tfind", "310"), ("threads", "#tin", "dmc 444"),
                                          ("compare", "#cin", "dmc 321")])
def test_the_cursor_stays_in_the_box_after_pressing_enter(open_page, tab, sel, text):
    page = open_page(stash("dmc|310"))
    page.click(f"[data-tab={tab}]")
    page.fill(sel, text)
    page.press(sel, "Enter")
    page.wait_for_timeout(120)
    assert page.evaluate("s => document.activeElement === document.querySelector(s)", sel), sel
    assert not page.errors


@pytest.mark.parametrize("tab,sel,button,text", [("threads", "#tin", "#tadd", "dmc 444"),
                                                 ("compare", "#cin", "#cadd", "dmc 321"),
                                                 ("palettes", "#ptxt", "#pgo", "dmc 310, dmc 321")])
def test_the_cursor_returns_to_the_box_after_clicking_its_button(open_page, tab, sel, button, text):
    page = open_page(stash("dmc|310"))
    page.click(f"[data-tab={tab}]")
    page.fill(sel, text)
    page.click(button)
    page.wait_for_timeout(120)
    assert page.evaluate("s => document.activeElement === document.querySelector(s)", sel), sel


def test_enter_in_the_number_box_runs_the_search(open_page):
    page = open_page()
    page.fill("#code", "321")
    page.press("#code", "Enter")
    page.wait_for_timeout(150)
    assert "321" in page.inner_text("#tgt1")
