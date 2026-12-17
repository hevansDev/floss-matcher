"""Assembles the single HTML page shown in the app's WebView."""
import base64
import json
from pathlib import Path

RES = Path(__file__).parent / "resources"


def build_page(state=None) -> str:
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
    html = html.replace("{{STATE}}", json.dumps(state or {"v": 2, "sort": "date-new", "items": [], "patterns": [], "cols": 6, "rows": 3, "per": 6, "spare": 0, "nbox": 1, "showde": False}))
    return html.replace("{{CSS}}", css).replace("{{DATA}}", json.dumps(data, separators=(",", ":")))
