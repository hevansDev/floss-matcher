"""Finding threads by number: leading zeros, brands and numbers that exist in several brands."""
import json

import pytest

from conftest import stash


@pytest.fixture
def page(open_page):
    return open_page()


def saved(page):
    return json.loads(page.evaluate("window.__collJSON"))["items"]


def add(page, text):
    page.click("[data-tab=threads]")
    page.fill("#tin", text)
    page.click("#tadd")
    page.wait_for_timeout(80)


def error_text(page):
    return page.inner_text("#terr") if page.is_visible("#terr") else ""


@pytest.mark.parametrize(
    "brand, code, expected",
    [
        ("dmc", "310", "310"), ("dmc", "0310", "310"), ("dmc", "ecru", "Ecru"), ("dmc", "B5200", "B5200"), ("dmc", "b5200", "B5200"),
        ("madeira", "101", "0101"), ("madeira", "0101", "0101"), ("madeira", "00101", "0101"),
        ("anchor", "130", "130"), ("anchor", "0130", "130"), ("anchor", "335", "335"), ("cosmo", "0351", "351"),
    ],
)
def test_codes_are_found_whatever_the_zeros_or_case(page, brand, code, expected):
    assert page.evaluate("([b, c]) => { const t = find(b, c); return t && t.c }", [brand, code]) == expected


@pytest.mark.parametrize("brand, code", [("dmc", "99999"), ("anchor", "99999"), ("madeira", "abc"), ("cosmo", "")])
def test_unknown_codes_are_not_found(page, brand, code):
    assert page.evaluate("([b, c]) => !!find(b, c)", [brand, code]) is False


def test_a_number_in_several_brands_is_not_guessed(page):
    add(page, "310")
    assert saved(page) == []
    message = error_text(page)
    assert "several brands" in message
    for brand in ("dmc 310", "anchor 310", "cosmo 310", "madeira 310"):
        assert brand in message


def test_a_number_in_only_one_brand_needs_no_prefix(page):
    add(page, "3865")  # only DMC has 3865
    assert [i["k"] for i in saved(page)] == ["dmc|3865"]


def test_compare_and_match_accept_the_same_forms(page):
    for text, label in [("dmc 310", "DMC 310"), ("anchor 0403", "Anchor 403"), ("madeira 101", "Madeira 0101"), ("#B02040", "#B02040"), ("b02040", "#B02040")]:
        got = page.evaluate("t => parseOne(t)", text)
        assert (got and got["label"]) == label, text
    assert page.evaluate("parseOne('nonsense words')") is None
    assert page.evaluate("parseOne('')") is None


@pytest.mark.parametrize("text, expected", [("#fff", "#ffffff"), ("A10C39", "#a10c39"), ("  #A10C39 ", "#a10c39"), ("#12345", None), ("#gggggg", None), ("", None)])
def test_hex_codes_are_parsed(page, text, expected):
    assert page.evaluate("t => parseHex(t)", text) == expected


def test_every_thread_in_the_data_can_be_found_by_its_own_code(page):
    missing = page.evaluate("T.filter(t => find(t.b, t.c) !== t).map(t => t.b + ' ' + t.c)")
    assert missing == []
