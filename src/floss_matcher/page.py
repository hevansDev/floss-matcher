# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Hugh Evans
"""Assembles the single HTML page shown in the app's WebView."""
import base64
import json
import re
from pathlib import Path

RES = Path(__file__).parent / "resources"


def build_page(state=None, mobile=False, charts=True) -> str:
    ratchet = RES / "ratchet"
    css = (ratchet / "ratchet.css").read_text(encoding="utf-8")
    # Use only the woff icon font, inlined, so no file:// font loading is needed.
    font = base64.b64encode((ratchet / "ratchicons.woff").read_bytes()).decode()
    start = css.index('src: url("../fonts/ratchicons.eot");')
    end = css.index("}", start)
    css = css[:start] + f'src: url("data:font/woff;base64,{font}") format("woff");' + css[end:]
    css += (ratchet / "ratchet-theme-ios.css").read_text(encoding="utf-8")
    css += (RES / "app.css").read_text(encoding="utf-8")

    data = json.loads((RES / "data.json").read_text(encoding="utf-8"))
    html = (RES / "ui.html").read_text(encoding="utf-8")
    state = state or {"v": 2, "sort": "date-new", "items": [], "patterns": [], "cols": 6, "rows": 3, "per": 6, "spare": 0, "nbox": 1, "showde": False}
    if mobile:  # phones have no file dialogs in Toga, so the page hides CSV import and export
        state = dict(state, mobile=True)
    if not charts:  # no PDF reader for iOS yet, so the page says so instead of offering to add one
        state = dict(state, noCharts=True)
    values = {"CHART": (RES / "chart.js").read_text(encoding="utf-8"), "STATE": _js_json(state), "CSS": css, "DATA": _js_json(data, compact=True)}
    # One pass, so text inside the saved state (a pattern name, say) is never mistaken for a placeholder.
    return re.sub(r"\{\{(STATE|CSS|DATA|CHART)\}\}", lambda m: values[m.group(1)], html)


def _js_json(obj, compact=False) -> str:
    """JSON that is safe to put inside a <script> element: nothing the user typed can close it."""
    text = json.dumps(obj, separators=(",", ":") if compact else None)
    for char, escaped in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        text = text.replace(char, escaped)
    return text
