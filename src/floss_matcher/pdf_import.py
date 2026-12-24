# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Hugh Evans
"""Reads the thread key out of a pattern PDF (no GUI, so it is easy to test).

A chart PDF is mostly symbols, grid rulers and page numbers, so a number on its
own is never enough. It counts as a thread only if something backs it up:
a brand name in front of it, the thread's colour name after it, or a place at
the start of a line on a page headed like a thread key.
"""
import json
import re
from pathlib import Path

BRANDS = ("dmc", "anchor", "cosmo", "madeira")
MAX_BYTES = 30_000_000
MAX_PAGES = 200

_CODE = re.compile(r"(?<![\w.,#/-])(b5200|ecru|white|blanc|e\d{3,4}|\d{1,5})(?![\w/%×-]|[.,]\d)", re.I)
_PREFIX = re.compile(r"\b(dmc|anchor|cosmo|madeira)\s*[#:.-]?\s*$", re.I)
_KEY_WORDS = re.compile(r"\b(colou?rs?|floss|strands?|stitches|skeins?|symbol|thread|key|legend)\b", re.I)
# "2 strands", "14 count", "3 skeins": a quantity at the start of a line, not a thread
_UNIT = re.compile(r"(strands?|count|ct|skeins?|x|by|cm|mm|inch(es)?|colou?rs?|stitches|pages?)\b|[.):/]", re.I)
# "1   ■  DMC 310": a number followed only by a symbol and a brand is the row number of a key table
_ROW_NUMBER = re.compile(r"\W*(?:\S\s+)?(dmc|anchor|cosmo|madeira)\s*[#:.-]?\s*", re.I)
_SHORT = {"lt": "light", "dk": "dark", "vy": "very", "v": "very", "md": "medium", "med": "medium",
          "ult": "ultra", "ul": "ultra", "brt": "bright", "gray": "grey", "pl": "pale"}
_MODIFIERS = {"light", "dark", "very", "medium", "ultra", "bright", "pale", "deep", "off"}


class PdfImportError(Exception):
    """A problem worth telling the user about, in plain words."""


def _words(text):
    return {_SHORT.get(w, w) for w in re.findall(r"[a-z]+", text.lower())} - _MODIFIERS


def _norm(code):
    return code.lower().lstrip("0") or "0"


def load_tables():
    data = json.loads((Path(__file__).parent / "resources" / "data.json").read_text(encoding="utf-8"))
    name_at = {"dmc": 2, "anchor": 3, "cosmo": 2, "madeira": 2}
    return {b: {_norm(t[0]): (t[0], t[name_at[b]]) for t in data[b]} for b in BRANDS}


def find_threads(pages, default_brand="dmc", tables=None):
    """pages: the text of each page. Returns ['dmc 310', ...] in the order first seen."""
    tables = tables or load_tables()
    default_brand = default_brand if default_brand in BRANDS else "dmc"
    named = {b for b in BRANDS for p in pages if re.search(rf"\b{b}\b", p, re.I)}
    if len(named) == 1:
        default_brand = named.pop()
    found = {}

    for page in pages:
        key_page = bool(_KEY_WORDS.search(page)) and any(re.search(rf"\b{b}\b", page, re.I) for b in BRANDS)
        for line in page.splitlines():
            matches = list(_CODE.finditer(line))
            listing = None  # brand of a "DMC 310, 321, 666" list still running
            list_end = 0
            for i, m in enumerate(matches):
                before = line[:m.start()]
                prefix = _PREFIX.search(before)
                if prefix:
                    brand = prefix.group(1).lower()
                elif listing and line[list_end:m.start()].strip() == ",":
                    brand = listing
                else:
                    brand = None
                thread = tables[brand or default_brand].get(_norm(m.group(1)))
                if not thread:
                    continue
                code, name = thread
                if brand:
                    listing, list_end = brand, m.end()
                elif i + 1 < len(matches) and _ROW_NUMBER.fullmatch(line[m.end():matches[i + 1].start()]):
                    continue
                else:
                    end = matches[i + 1].start() if i + 1 < len(matches) else len(line)
                    after = line[m.end():end][:40]
                    word_code = not m.group(1)[-1].isdigit()  # "White" is also just a word
                    lead = before.strip()
                    at_start = len(lead) <= 2 and not lead.isdigit()  # at most a chart symbol first
                    by_name = bool(_words(name) & _words(after)) and not word_code
                    rest = line[m.end():].strip()
                    by_place = key_page and at_start and bool(rest) and not _UNIT.match(rest) and len(matches) < 4
                    if not (by_name or by_place):
                        continue
                    brand = default_brand
                found.setdefault((brand, _norm(code)), f"{brand} {code}")
    return list(found.values())


def page_texts(path):
    """The text of each page of a PDF file."""
    from pypdf import PdfReader  # imported late so the rest of the app starts without it

    path = Path(path)
    if path.stat().st_size > MAX_BYTES:
        raise PdfImportError("that file is larger than 30 MB")
    try:
        reader = PdfReader(path)
        if reader.is_encrypted and not reader.decrypt(""):
            raise PdfImportError("that PDF needs a password")
        if len(reader.pages) > MAX_PAGES:
            raise PdfImportError(f"that PDF has more than {MAX_PAGES} pages")
        texts = []
        for page in reader.pages:
            try:
                texts.append(page.extract_text(extraction_mode="layout") or "")
            except Exception:  # layout mode fails on some unusual fonts
                texts.append(page.extract_text() or "")
        return texts
    except PdfImportError:
        raise
    except Exception as exc:
        raise PdfImportError("that file couldn't be read as a PDF") from exc
