import asyncio
from datetime import datetime
import json
import shutil
import webbrowser
from urllib.parse import urlparse
from pathlib import Path

import toga
from toga.style import Pack

from floss_matcher.page import build_page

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


class FlossMatcher(toga.App):
    @property
    def collection_file(self) -> Path:
        return Path(self.paths.data) / "collection.json"

    def load_collection(self) -> dict:
        path = self.collection_file
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return dict(EMPTY, items=[])
        except (OSError, ValueError):
            # Unreadable file: keep a copy rather than overwrite it.
            shutil.copy2(path, path.with_suffix(".unreadable.json"))
            return dict(EMPTY, items=[])
        state = normalise(raw)
        shutil.copy2(path, path.with_name("collection.previous-launch.json"))  # safety net, refreshed each launch
        if raw != state:  # older format: keep a backup of it, then upgrade
            name = "collection.original-format.json" if isinstance(raw, list) else "collection.before-skein-counts.json"
            backup = path.with_name(name)
            if not backup.exists():
                shutil.copy2(path, backup)
            self.save_collection(state)
        return state

    def save_collection(self, state: dict) -> None:
        path = self.collection_file
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state), encoding="utf-8")
        tmp.replace(path)  # atomic, so a crash can't leave a half-written file

    def on_nav(self, widget, url, **kwargs):
        # Links to other sites (e.g. the donation page) open in the default browser, not inside the app.
        u = urlparse(url)
        if u.scheme in ("http", "https") and u.hostname != "floss-matcher.invalid":
            webbrowser.open(url)
            return False
        return True

    def startup(self):
        self.saved = self.load_collection()
        self.view = toga.WebView(style=Pack(flex=1), on_navigation_starting=self.on_nav)
        self.view.set_content("https://floss-matcher.invalid/", build_page(self.saved))
        self.main_window = toga.MainWindow(title=self.formal_name, size=(420, 760))
        self.main_window.content = self.view
        self.main_window.show()
        self.loop.create_task(self.persist_loop())

    async def persist_loop(self):
        """The page keeps window.__collJSON up to date; write it out when it changes."""
        while True:
            await asyncio.sleep(1)
            try:
                raw = await self.view.evaluate_javascript("window.__collJSON")
                state = normalise(json.loads(raw)) if raw else None
                if state is not None and state != self.saved:
                    self.save_collection(state)
                    self.saved = state
                if await self.view.evaluate_javascript("window.__csvReq||0"):
                    await self.view.evaluate_javascript("window.__csvReq=0")
                    await self.export_csv()
                if await self.view.evaluate_javascript("window.__importReq||0"):
                    await self.view.evaluate_javascript("window.__importReq=0")
                    await self.import_csv()
            except Exception as exc:  # keep the loop alive through page reloads
                print(f"collection save skipped: {exc}")


    async def export_csv(self):
        text = await self.view.evaluate_javascript("window.__csv||''")
        if not text:
            return
        name = await self.view.evaluate_javascript("window.__csvName||''")
        name = Path(str(name)).name or f"floss-collection-{datetime.now():%Y-%m-%d}.csv"
        try:
            dialog = toga.SaveFileDialog("Save CSV", name, ["csv"])
            path = await self.main_window.dialog(dialog)
            if not path:
                await self.view.evaluate_javascript("window.__exportDone('Export cancelled.')")
                return
            path = Path(path)
            # BOM so Excel reads the accents and the ≈ in names correctly
            path.write_text(text, encoding="utf-8-sig", newline="")
            msg = json.dumps(f"Saved {path.name} ({max(0, text.count(chr(10)) - 1)} rows).")
            await self.view.evaluate_javascript(f"window.__exportDone({msg})")
        except Exception as exc:
            msg = json.dumps(f"Couldn't save the file: {exc}")
            await self.view.evaluate_javascript(f"window.__exportDone({msg}, true)")


    async def import_csv(self):
        try:
            path = await self.main_window.dialog(toga.OpenFileDialog("Import collection CSV", file_types=["csv", "txt"]))
            if not path:
                await self.view.evaluate_javascript("window.__exportDone('Import cancelled.')")
                return
            path = Path(path)
            if path.stat().st_size > 5_000_000:
                raise ValueError("that file is larger than 5 MB")
            text = path.read_text(encoding="utf-8-sig")
            await self.view.evaluate_javascript(f"window.__importCSV({json.dumps(text)})")
        except Exception as exc:
            msg = json.dumps(f"Couldn't read the file: {exc}")
            await self.view.evaluate_javascript(f"window.__exportDone({msg}, true)")


def main():
    return FlossMatcher()
