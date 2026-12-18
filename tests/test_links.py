"""Links to sources: they must be real links, and they must open in the browser, never inside the app."""
import re

import pytest

from conftest import ROOT
from floss_matcher.links import opens_in_browser

UI = (ROOT / "src/floss_matcher/resources/ui.html").read_text(encoding="utf-8")
SOURCES = UI[UI.index('id="p-sources"'):]


@pytest.mark.parametrize(
    "url, external",
    [
        ("https://github.com/hevansDev/floss-matcher", True),
        ("http://example.com/x", True),
        ("https://ko-fi.com/hughevans", True),
        ("https://floss-matcher.invalid/", False),
        ("https://floss-matcher.invalid/#x", False),
        ("javascript:alert(1)", False),
        ("file:///etc/passwd", False),
        ("data:text/html,hi", False),
        ("about:blank", False),
        ("", False),
        ("https://", False),
    ],
)
def test_only_other_websites_open_in_the_browser(url, external):
    assert opens_in_browser(url) is external


def test_every_source_on_the_sources_tab_is_a_clickable_link():
    hrefs = re.findall(r'<a href="([^"]+)"', SOURCES)
    assert hrefs, "the About tab has no links"
    assert all(h.startswith("https://") for h in hrefs)
    for repo in ("HoangEditor/embroidery-floss-matcher", "ljcortesr/colorPalette", "embroidery-space/embroiderly",
                 "tallcoleman/CosmoToRGB", "inkstitch/inkstitch", "twbs/ratchet", "hevansDev/floss-matcher"):
        assert f"https://github.com/{repo}" in hrefs, repo
    assert "https://beeware.org" in hrefs


def test_no_source_is_left_as_plain_text():
    plain = re.sub(r"<a [^>]*>.*?</a>", "", SOURCES, flags=re.S)
    assert not re.search(r"github\.com/[\w.-]+/[\w.-]+", plain)
    assert "beeware.org" not in plain


def test_links_are_safe_and_every_one_goes_through_the_browser_rule():
    for tag in re.findall(r"<a [^>]*href=[^>]*>", UI):
        if "${" in tag:
            continue  # links built at run time are covered by their own tests
        assert 'rel="noopener"' in tag, tag
        assert "javascript:" not in tag and "target=" not in tag, tag
        href = re.search(r'href="([^"]+)"', tag).group(1)
        assert opens_in_browser(href), href


def test_the_kofi_and_repo_links_sit_together_at_the_top_of_about(open_page):
    page = open_page()
    page.click("[data-tab=sources]")
    first = page.evaluate("[...document.querySelectorAll('#p-sources .src')][0].querySelectorAll('a').length")
    assert first == 2
    hrefs = page.evaluate("[...document.querySelector('#p-sources .src').querySelectorAll('a')].map(a => a.href)")
    assert hrefs == ["https://github.com/hevansDev/floss-matcher", "https://ko-fi.com/hughevans"]
    assert page.evaluate("document.getElementById('supportbox')") is None
    for sel in ("#kofi",):
        box = page.locator(sel).bounding_box()
        assert box["height"] >= 44 and box["y"] < 400  # near the top, easy to tap


def test_links_stand_out_from_the_text_around_them(open_page):
    page = open_page()
    page.click("[data-tab=sources]")
    link = page.locator("#p-sources .src a").first
    style = link.evaluate("e => { const s = getComputedStyle(e); return [s.textDecorationLine, s.color] }")
    assert "underline" in style[0]
    assert link.evaluate("e => e.getAttribute('href').startsWith('https://')")
