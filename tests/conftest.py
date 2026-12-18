"""Shared test setup.

Python tests need nothing but pytest. Browser tests drive the real page in a
headless browser with Playwright; they are skipped if Playwright or a browser
is missing, so `pytest` always runs whatever it can.
"""
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from floss_matcher.page import build_page  # noqa: E402
from floss_matcher.store import EMPTY, normalise  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
DATA = json.loads((ROOT / "src/floss_matcher/resources/data.json").read_text(encoding="utf-8"))


def pytest_collection_modifyitems(config, items):
    pass


@pytest.fixture(scope="session")
def data():
    return DATA


@pytest.fixture(scope="session")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        b = None
        if not os.environ.get("CI"):
            try:
                b = p.chromium.launch(channel="chrome")
            except Exception:
                b = None
        if b is None:
            try:
                b = p.chromium.launch()
            except Exception as e:  # browser not installed
                pytest.skip(f"no browser available: {e}")
        yield b
        b.close()


@pytest.fixture
def open_page(browser, tmp_path):
    """open_page(state=None, width=390, height=844) -> Playwright page.

    Console errors and uncaught exceptions are collected in page.errors.
    """
    pages = []

    def _open(state=None, width=390, height=844, scheme="light"):
        path = tmp_path / f"page{len(pages)}.html"
        path.write_text(build_page(normalise(state) if state is not None else None), encoding="utf-8")
        pg = browser.new_page(viewport={"width": width, "height": height}, color_scheme=scheme)
        pg.errors = []
        pg.on("console", lambda m: pg.errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.goto(path.as_uri())
        pg.wait_for_timeout(150)
        pages.append(pg)
        return pg

    yield _open
    for pg in pages:
        pg.close()


def stash(*keys, qty=None, t0=1_700_000_000_000):
    """A saved state holding the given 'brand|code' keys, oldest first."""
    return {
        "v": 2,
        "sort": "date-new",
        "items": [{"k": k, "t": t0 + i * 1000, "q": (qty or {}).get(k, 1), "l": None} for i, k in enumerate(keys)],
        "patterns": [],
    }
