# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Hugh Evans
"""The patterns kept on this computer: one folder each, beside the stash file.

<root>/<id>/meta.json       name, threads and pages (never changes after import)
<root>/<id>/progress.json   stitches marked off and any grid set by hand
<root>/<id>/page-N.png      page pictures
<root>/<id>/chart.pdf       a copy of the original
"""
import base64
import json
import shutil
import time
from pathlib import Path

from floss_matcher.chart import read_chart
from floss_matcher.pdf_import import find_threads, page_texts


def _write(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value), encoding="utf-8")
    tmp.replace(path)


def _read(path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _folder(root, pattern_id):
    if not str(pattern_id).isdigit():
        raise ValueError("not a pattern")
    return Path(root) / str(pattern_id)


def add_pattern(pdf, root, default_brand="dmc"):
    """Reads a chart PDF into the library and returns its meta."""
    pdf, root = Path(pdf), Path(root)
    threads = find_threads(page_texts(pdf), default_brand)  # also checks size, pages and password
    pattern_id = str(int(time.time() * 1000))
    building = root / f".{pattern_id}"
    building.mkdir(parents=True)
    try:
        pages = []
        for n, (picture, info) in enumerate(read_chart(pdf, threads)):
            (building / f"page-{n}.png").write_bytes(picture)
            pages.append(info)
        shutil.copy2(pdf, building / "chart.pdf")
        meta = {"id": pattern_id, "name": pdf.stem, "threads": threads, "pages": pages}
        _write(building / "meta.json", meta)
        building.rename(root / pattern_id)
    finally:
        shutil.rmtree(building, ignore_errors=True)
    return meta


def summary(meta, progress):
    done = progress.get("done", {})
    total = marked = 0
    for n, page in enumerate(meta["pages"]):
        cells = {f"{c},{r}" for c, r, _ in page["cells"]}
        total += len(cells)
        marked += len(cells & set(done.get(str(n), [])))
    return {"id": meta["id"], "name": meta["name"], "pages": len(meta["pages"]),
            "threads": len(meta["threads"]), "total": total, "done": marked}


def list_patterns(root):
    """Newest first. A folder that can't be read is left alone and left out."""
    out = []
    for folder in sorted(Path(root).glob("[0-9]*"), reverse=True):
        meta = _read(folder / "meta.json")
        if meta:
            out.append(summary(meta, _read(folder / "progress.json", {})))
    return out


def load_pattern(root, pattern_id):
    folder = _folder(root, pattern_id)
    meta = _read(folder / "meta.json")
    if not meta:
        raise ValueError("that pattern's files are missing or damaged")
    return meta, _read(folder / "progress.json", {})


def page_uri(root, pattern_id, n):
    data = (_folder(root, pattern_id) / f"page-{int(n)}.png").read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode()


def save_progress(root, pattern_id, progress):
    folder = _folder(root, pattern_id)
    if folder.is_dir() and isinstance(progress, dict):
        _write(folder / "progress.json", progress)


def delete_pattern(root, pattern_id):
    shutil.rmtree(_folder(root, pattern_id), ignore_errors=True)
