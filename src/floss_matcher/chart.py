# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Hugh Evans
"""Turns a chart PDF into page pictures and, where it can, a grid of stitches.

Most charts made by software draw each stitch as a text character. The same
character sits next to the thread number in the key, so the two can be matched
and the characters' positions give the grid. Charts drawn any other way still
get page pictures, and the grid can be set by hand in the app.
"""
import struct
import zlib
from collections import Counter
from statistics import median

from floss_matcher.pdf_import import BRANDS

MAX_PIXELS = 3200  # longest side of a page picture
MAX_CHART_PAGES = 60
MIN_STITCHES = 12


def png(width, height, channels, stride, buffer):
    """A PNG file from raw RGB or RGBX rows, using only the standard library."""
    raw = bytes(buffer)
    rows = []
    for y in range(height):
        row = raw[y * stride:y * stride + width * channels]
        if channels == 4:
            rgb = bytearray(width * 3)
            rgb[0::3], rgb[1::3], rgb[2::3] = row[0::4], row[1::4], row[2::4]
            row = bytes(rgb)
        rows.append(b"\x00" + row)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(b"".join(rows), 6)) + chunk(b"IEND", b"")


def page_chars(page):
    """[(character, centre x, centre y, height, width)] in PDF points, y upwards.

    Symbol fonts often put their shapes on codes that aren't "printable", so every
    character except blank space is kept.
    """
    import pypdfium2.raw as raw

    text = page.get_textpage()
    out = []
    for i in range(text.count_chars()):
        code = raw.FPDFText_GetUnicode(text, i)
        if code <= 0x20 or code == 0xA0:
            continue
        left, bottom, right, top = text.get_charbox(i, loose=True)
        out.append((chr(code), (left + right) / 2, (bottom + top) / 2, top - bottom, right - left))
    return out


def _lines(chars):
    """Characters grouped into lines, top to bottom, each left to right."""
    if not chars:
        return []
    tolerance = max(median(c[3] for c in chars) * 0.3, 0.5)
    lines, last = [], None
    for c in sorted(chars, key=lambda c: -c[2]):
        if last is None or last - c[2] > tolerance:
            lines.append([])
        lines[-1].append(c)
        last = c[2]
    return [sorted(line, key=lambda c: c[1]) for line in lines]


def _words(line):
    words, edge = [], None
    for ch, x, _, height, width in line:
        if edge is None or x - width / 2 - edge > height * 0.12:  # a space is wider than this
            words.append("")
        words[-1] += ch
        edge = x + width / 2
    return words


def key_symbols(pages_chars, threads):
    """{symbol: index into threads} read from the key lines ('■ 310 Black')."""
    wanted = {}
    for i, t in enumerate(threads):
        wanted.setdefault(t.split()[1].lower(), i)
    found, used = {}, set()
    for chars in pages_chars:
        for line in _lines(chars):
            words = _words(line)
            for n, word in enumerate(words):
                i = wanted.get(word.lower())
                if i is None or i in used:
                    continue
                before = n - 1
                while before >= 0 and words[before].lower() in BRANDS:
                    before -= 1
                if before >= 0 and len(words[before]) == 1 and words[before] not in ",:#;.-" and words[before] not in found:
                    found[words[before]] = i
                    used.add(i)
    return found


def _pitch(groups, axis):
    """The most common distance between neighbouring symbols along one axis."""
    gaps = Counter()
    for group in groups:
        values = sorted(c[axis] for c in group)
        gaps.update(round(b - a, 1) for a, b in zip(values, values[1:]) if b - a > 2)
    return gaps.most_common(1)[0][0] if gaps else None


def _fit(values, pitch):
    """Positions as whole steps of one regular spacing: (origin, pitch, steps)."""
    start = values[0]
    offset = median(((v - start + pitch / 2) % pitch) - pitch / 2 for v in values)
    steps = [round((v - start - offset) / pitch) for v in values]
    # least squares, so a slightly rounded spacing doesn't drift across a wide chart
    mean_s, mean_v = sum(steps) / len(steps), sum(values) / len(values)
    spread = sum((s - mean_s) ** 2 for s in steps)
    if spread:
        pitch = sum((s - mean_s) * (v - mean_v) for s, v in zip(steps, values)) / spread
    return mean_v - mean_s * pitch, pitch, steps


def find_grid(chars, symbols):
    """The stitches on one page, or None if there is no regular grid of key symbols.

    Returns {'x0','y0' (centre of the first cell, PDF points), 'dx','dy','cols','rows','cells': [[col,row,thread]]}.
    """
    marks = [c for c in chars if c[0] in symbols]
    if len(marks) < MIN_STITCHES:
        return None
    across = _lines(marks)
    columns = {}
    for c in marks:
        columns.setdefault(round(c[1]), []).append(c)
    dx = _pitch(across, 1)
    dy = _pitch(columns.values(), 2) or dx
    if not dx or not dy:
        return None
    x0, dx, cols = _fit([c[1] for c in marks], dx)
    y0, dy, rows = _fit([-c[2] for c in marks], dy)  # rows count downwards
    good = [(c, col, row) for c, col, row in zip(marks, cols, rows)
            if abs(c[1] - (x0 + col * dx)) <= dx * 0.25 and abs(-c[2] - (y0 + row * dy)) <= dy * 0.25]
    if len(good) < max(MIN_STITCHES, len(marks) * 0.8):
        return None
    first_col, first_row = min(g[1] for g in good), min(g[2] for g in good)
    cells = {(col - first_col, row - first_row): symbols[c[0]] for c, col, row in good}
    width, height = max(k[0] for k in cells) + 1, max(k[1] for k in cells) + 1
    if width < 4 or height < 2:
        return None
    return {"x0": x0 + first_col * dx, "y0": -(y0 + first_row * dy), "dx": dx, "dy": dy,
            "cols": width, "rows": height, "cells": [[c, r, t] for (c, r), t in sorted(cells.items())]}


def read_chart(path, threads):
    """Yields (png bytes, page info) for each page worth showing.

    Page info has the picture size and, when found, the grid in picture pixels.
    """
    import pypdfium2 as pdfium  # imported late so the rest of the app starts without it

    document = pdfium.PdfDocument(str(path))
    try:
        count = min(len(document), MAX_CHART_PAGES * 2)
        chars = [page_chars(document[i]) for i in range(count)]
        symbols = key_symbols(chars, threads)
        grids = [find_grid(c, symbols) for c in chars]
        chosen = [i for i in range(count) if grids[i]] or list(range(count))
        for i in chosen[:MAX_CHART_PAGES]:
            page = document[i]
            width, height = page.get_size()
            scale = min(MAX_PIXELS / max(width, height), 4)
            bitmap = page.render(scale=scale, rev_byteorder=True)
            info = {"w": bitmap.width, "h": bitmap.height, "page": i + 1, "grid": None, "cells": []}
            grid = grids[i]
            if grid:
                info["grid"] = {"x0": grid["x0"] * scale, "y0": (height - grid["y0"]) * scale,
                                "dx": grid["dx"] * scale, "dy": grid["dy"] * scale,
                                "cols": grid["cols"], "rows": grid["rows"]}
                info["cells"] = grid["cells"]
            used = {t: s for s, t in symbols.items()}
            info["symbols"] = used
            yield png(bitmap.width, bitmap.height, bitmap.n_channels, bitmap.stride, bitmap.buffer), info
    finally:
        document.close()
