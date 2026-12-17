# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Hugh Evans
import asyncio
from datetime import datetime
import json
import shutil
import webbrowser
from pathlib import Path

import toga
from toga.style import Pack

from floss_matcher.links import opens_in_browser
from floss_matcher.page import build_page
from floss_matcher.store import EMPTY, normalise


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
        # Links to other sites (a source, the donation page) open in the default browser, not inside the app.
        if opens_in_browser(url):
            webbrowser.open(url)
            return False
        return True

    def startup(self):
        self.saved = self.load_collection()
        self.view = toga.WebView(style=Pack(flex=1), on_navigation_starting=self.on_nav)
        self.view.set_content("https://floss-matcher.invalid/", build_page(self.saved, mobile=toga.platform.current_platform in ("android", "iOS")))
        self.main_window = toga.MainWindow(title=self.formal_name, size=(1180, 800))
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
