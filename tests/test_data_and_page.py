"""Colour data integrity and page assembly."""
import json
import re

from conftest import ROOT, DATA
from floss_matcher.page import build_page
from floss_matcher.store import normalise

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def test_every_brand_is_present_with_a_sensible_size():
    minimums = {"dmc": 491, "anchor": 440, "cosmo": 500, "madeira": 369}
    for brand, n in minimums.items():
        assert len(DATA[brand]) >= n, brand
    assert set(DATA) == set(minimums)


def test_every_colour_is_a_valid_hex():
    for brand, rows in DATA.items():
        for row in rows:
            assert HEX.match(row[1]), (brand, row)


def test_codes_are_unique_and_not_blank_within_each_brand():
    for brand, rows in DATA.items():
        codes = [r[0] for r in rows]
        assert all(str(c).strip() for c in codes), brand
        lowered = [str(c).lower() for c in codes]
        assert len(lowered) == len(set(lowered)), f"duplicate code in {brand}"


def test_known_threads_are_there():
    dmc = {r[0].lower() for r in DATA["dmc"]}
    assert {"310", "321", "b5200", "01", "35", "ecru", "white", "3865"} <= dmc
    anchor = {r[0] for r in DATA["anchor"]}
    assert {"335", "241", "830", "1046", "403"} <= anchor
    assert "0101" in {r[0] for r in DATA["madeira"]}, "Madeira codes keep their leading zero"


def test_anchor_equivalents_point_at_real_dmc_codes():
    dmc = {str(r[0]).lower() for r in DATA["dmc"]}
    missing = [(r[0], ref) for r in DATA["anchor"] for ref in r[2] if str(ref).lower() not in dmc]
    # a few charted DMC codes are outside our DMC list; this guards against a wholesale mismatch
    assert len(missing) < 0.05 * len(DATA["anchor"]), missing[:10]


def test_known_dmc_colours_are_close_to_their_published_values():
    by = {r[0]: r[1].lower() for r in DATA["dmc"]}
    assert by["310"] in ("#000000", "#010101", "#000001")
    assert by["White"] == "#ffffff"


def test_page_embeds_state_and_data_and_leaves_no_placeholders():
    html = build_page(normalise({"items": [{"k": "dmc|310", "t": 1, "q": 2, "l": None}]}))
    for token in ("{{STATE}}", "{{CSS}}", "{{DATA}}"):
        assert token not in html
    assert '"dmc|310"' in html


def test_text_a_user_types_cannot_break_out_of_the_page():
    """A saved pattern name or note is user text that goes into the page source."""
    nasty = '</script><script>window.__pwned=1</script> {{DATA}} {{CSS}} {{STATE}}'
    html = build_page(normalise({"items": [], "patterns": [{"name": nasty, "text": nasty}]}))
    assert "</script><script>window.__pwned" not in html
    # the real placeholders were each filled once, and the typed text did not trigger a second fill
    assert "const DATA={{DATA}}" not in html and "window.__STATE__={{STATE}}" not in html and "<style>{{CSS}}" not in html
    assert html.count("const DATA={") == 1
    assert html.count('"dmc":[[') == 1, "the colour data must be inserted exactly once"


def test_the_page_is_a_single_self_contained_document():
    html = build_page()
    assert html.lstrip().lower().startswith("<!doctype html")
    # Links the reader taps are fine; nothing may be *loaded* from the internet.
    assert not re.search(r'<(?:script|img|iframe|link|source|audio|video)[^>]*(?:src|href)="https?://', html), "the app must work offline"
    assert not re.search(r"url\(\s*['\"]?https?://|@import", html)


def test_every_data_source_is_credited_on_the_sources_tab():
    ui = (ROOT / "src/floss_matcher/resources/ui.html").read_text(encoding="utf-8")
    for credit in ("Ink/Stitch", "Embroiderly", "CosmoToRGB", "HoangEditor", "ljcortesr", "Ratchet", "BeeWare", "GPL-3.0", "MIT"):
        assert credit in ui, credit


def test_the_whole_project_is_gpl3_and_says_so_everywhere():
    licence = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "GNU GENERAL PUBLIC LICENSE" in licence and "Version 3, 29 June 2007" in licence
    assert "MIT License" not in licence, "the project's own licence is GPL-3.0, not MIT"
    ui = (ROOT / "src/floss_matcher/resources/ui.html").read_text(encoding="utf-8")
    sources = ui[ui.index('id="p-sources"'):]
    assert "GNU General Public License, version 3" in sources and "Hugh Evans" in sources
    assert "github.com/hevansDev/floss-matcher" in sources
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "GPL-3.0" in readme and "MIT licence" not in readme.split("## Licence and credits")[1]
    assert "GPL-3.0" in (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")


def test_every_python_file_carries_the_licence_header():
    for path in (ROOT / "src/floss_matcher").glob("*.py"):
        assert "SPDX-License-Identifier: GPL-3.0-only" in path.read_text(encoding="utf-8")[:200], path.name


def test_sources_with_no_licence_are_never_described_as_licensed():
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    for name in ("HoangEditor", "ljcortesr"):
        line = next(l for l in notice.splitlines() if name in l and l.startswith("|"))
        assert "No licence declared" in line
    ui = (ROOT / "src/floss_matcher/resources/ui.html").read_text(encoding="utf-8")
    assert ui.count("No licence declared by the author") == 2


def test_the_notice_lists_every_source_the_app_credits():
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    for name in ("Ratchet", "Embroiderly", "Ink/Stitch", "CosmoToRGB", "HoangEditor", "ljcortesr", "BeeWare"):
        assert name in notice, name
