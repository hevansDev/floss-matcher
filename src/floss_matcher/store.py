# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Hugh Evans
"""Save-file format. Kept free of any GUI imports so it can be tested on its own."""


EMPTY = {"v": 2, "sort": "date-new", "items": [], "patterns": [], "cols": 6, "rows": 3, "per": 6, "spare": 0, "nbox": 1, "showde": False}


def normalise(data) -> dict:
    """Accept the original format (a plain list of "brand|number" strings) or
    the v2 format, and return v2. Nothing is ever discarded: entries from the
    original format keep their order and simply have no date (t = None)."""
    if isinstance(data, list):
        data = {"items": data}
    if not isinstance(data, dict):
        return dict(EMPTY, items=[])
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

    per = num("per", 1, 50, 6)
    geometry = {"cols": num("cols", 1, 30, 6), "rows": num("rows", 1, 26, 3), "per": per, "spare": num("spare", 0, per - 1, 0), "nbox": num("nbox", 1, 99, 1), "showde": bool(data.get("showde", False))}
    return {"v": 2, "sort": data.get("sort") or "date-new", "items": items, "patterns": patterns, **geometry}
