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

from floss_matcher import android_picker, library
from floss_matcher.links import opens_in_browser
from floss_matcher.page import build_page
from floss_matcher.pdf_import import PdfImportError
from floss_matcher.store import EMPTY, normalise


class FlossMatcher(toga.App):
    @property
    def collection_file(self) -> Path:
        return Path(self.paths.data) / "collection.json"

    @property
    def pattern_root(self) -> Path:
        return Path(self.paths.data) / "patterns"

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
        self.view.set_content("https://floss-matcher.invalid/", build_page(dict(self.saved, library=library.list_patterns(self.pattern_root)), mobile=toga.platform.current_platform in ("android", "iOS"), charts=toga.platform.current_platform != "iOS"))
        self.main_window = toga.MainWindow(title=self.formal_name, size=(1180, 800))
        self.main_window.content = self.view
        self.main_window.show()
        self.loop.create_task(self.persist_loop())

    async def persist_loop(self):
        """The page keeps window.__collJSON up to date; write it out when it changes."""
        progress = {}  # pattern id -> what is on disk
        while True:
            await asyncio.sleep(0.25)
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
                marked = await self.view.evaluate_javascript("window.__progJSON||''")
                for pattern_id, value in (json.loads(marked) if marked else {}).items():
                    if progress.get(pattern_id) != value:
                        library.save_progress(self.pattern_root, pattern_id, value)
                        progress[pattern_id] = value
                command = await self.view.evaluate_javascript("window.__chartCmd||''")
                if command:
                    await self.view.evaluate_javascript("window.__chartCmd=''")
                    await self.chart_command(json.loads(command))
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

    async def call_page(self, function, *args):
        await self.view.evaluate_javascript(f"window.{function}({','.join(json.dumps(x) for x in args)})")

    async def chart_command(self, command):
        """One request from the Patterns tab: add, open, page, delete or list."""
        op, root = command.get("op"), self.pattern_root
        try:
            if op == "add":
                await self.add_pattern(str(command.get("brand", "dmc")))
            elif op == "open":
                await self.call_page("__chart", *library.load_pattern(root, command["id"]))
            elif op == "page":
                uri = library.page_uri(root, command["id"], command["n"])
                await self.call_page("__chartPage", command["id"], command["n"], uri)
            elif op in ("delete", "list"):
                if op == "delete":
                    library.delete_pattern(root, command["id"])
                await self.call_page("__library", library.list_patterns(root))
        except PdfImportError as exc:
            await self.call_page("__pdfDone", f"Couldn't add it: {exc}.", True)
        except Exception as exc:
            await self.call_page("__pdfDone", f"Something went wrong: {exc}", True)

    async def add_pattern(self, brand):
        if toga.platform.current_platform == "android":
            path = await android_picker.pick_pdf(self, self.paths.cache / "import")
        else:
            path = await self.main_window.dialog(toga.OpenFileDialog("Add pattern PDF", file_types=["pdf"]))
        if not path:
            await self.call_page("__pdfDone", "Cancelled.")
            return
        await self.call_page("__pdfDone", "Reading the chart…")
        # A big chart takes a while to read, so keep it off the window's thread.
        meta = await asyncio.to_thread(library.add_pattern, path, self.pattern_root, brand)
        await self.call_page("__newPalette", meta["name"], meta["threads"])
        await self.call_page("__library", library.list_patterns(self.pattern_root))
        await self.call_page("__chart", meta, {})


def main():
    return FlossMatcher()
