# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Hugh Evans
"""Save-file format. Kept free of any GUI imports so it can be tested on its own."""


EMPTY = {"v": 2, "sort": "date-new", "items": [], "patterns": [], "cols": 6, "rows": 3, "per": 6, "spare": 0, "nbox": 1, "showde": False, "theme": "system", "layout": None,
         "boxes": [{"cols": 6, "rows": 3, "per": 6}]}


def normalise(data) -> dict:
    """Accept the original format (a plain list of "brand|number" strings) or
    the v2 format, and return v2. Nothing is ever discarded: entries from the
    original format keep their order and simply have no date (t = None)."""
    if isinstance(data, list):
        data = {"items": data}
    if not isinstance(data, dict):
        return dict(EMPTY, items=[], patterns=[], boxes=[dict(EMPTY["boxes"][0])])
    items = []
    for x in data.get("items", []):
        if isinstance(x, str):
            items.append({"k": x, "t": None, "q": 1, "l": None})
        elif isinstance(x, dict) and isinstance(x.get("k"), str):
            t = x.get("t")
            q = x.get("q")
            q = min(int(q), 999) if isinstance(q, int) and not isinstance(q, bool) and q >= 0 else 1
            loc = x.get("l")
            if not (isinstance(loc, dict) and all(isinstance(loc.get(n), int) and not isinstance(loc.get(n), bool) and loc[n] >= 1 for n in ("b", "s"))):
                loc = None
            else:
                loc = {"b": loc["b"], "s": loc["s"]}
            items.append({"k": x["k"], "t": t if isinstance(t, (int, float)) else None, "q": q, "l": loc})
    patterns = [
        {"id": q.get("id"), "name": q["name"], "text": q["text"], "brand": q.get("brand", "dmc")}
        for q in data.get("patterns", [])
        if isinstance(q, dict) and isinstance(q.get("name"), str) and isinstance(q.get("text"), str)
    ]
    def num(name, lo, hi, default):
        v = data.get(name)
        return v if isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi else default

    legacy = {"cols": num("cols", 1, 30, 6), "rows": num("rows", 1, 26, 3), "per": num("per", 1, 50, 6)}
    # Boxes are a flat list, one entry per box, so box numbers in saved locations never shift.
    # An entry that can't be read takes the shape of the box before it (or the old single-shape settings).
    def box(g):
        if not isinstance(g, dict):
            return None
        out = {}
        for name, hi in (("cols", 30), ("rows", 26), ("per", 50)):
            v = g.get(name)
            if not (isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= hi):
                return None
            out[name] = v
        return out

    raw = data.get("boxes")
    boxes = []
    if isinstance(raw, list) and raw:
        for g in raw[:99]:
            boxes.append(box(g) or (dict(boxes[-1]) if boxes else dict(legacy)))
    else:
        boxes = [dict(legacy) for _ in range(num("nbox", 1, 99, 1))]
    lay = data.get("layout")
    layout = None
    if isinstance(lay, dict):
        layout = {"mode": lay.get("mode") if lay.get("mode") in ("fam-num", "rainbow", "brand-num") else "fam-num",
                  "split": bool(lay.get("split")), "auto": lay.get("auto") is not False}
    first = boxes[0]
    spare = num("spare", 0, min(g["per"] for g in boxes) - 1, 0)
    # The old single-shape fields stay in the file, describing box 1, so older readers still work.
    geometry = {"cols": first["cols"], "rows": first["rows"], "per": first["per"], "spare": spare,
                "nbox": len(boxes), "boxes": boxes, "showde": bool(data.get("showde", False)),
                "theme": data.get("theme") if data.get("theme") in ("system", "light", "dark") else "system",
                "layout": layout}
    return {"v": 2, "sort": data.get("sort") or "date-new", "items": items, "patterns": patterns, **geometry}
