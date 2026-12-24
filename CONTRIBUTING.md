# Contributing to Floss Matcher

Notes for people who want to run, change or build the app. If you only want to use it, see the [README](README.md).

## How it is built

- A [BeeWare](https://beeware.org) app: Python, [Toga](https://toga.readthedocs.io) and [Briefcase](https://briefcase.readthedocs.io).
- The whole interface is one web page shown in a single Toga `WebView`. All screens and colour maths are in JavaScript. Python builds the page, shows the window and saves your data.
- Styling is [Ratchet 2](https://github.com/twbs/ratchet) (MIT) plus `app.css`. Corners are square on purpose.

```
pyproject.toml                    app name, version, platform requirements
src/floss_matcher/
  app.py                          window, saving/loading, CSV dialogs, opening links
  page.py                         assembles the single page from the files below
  store.py                        the save-file format (no GUI, so it is easy to test)
  pdf_import.py                   reads the thread key from a pattern PDF
  chart.py                        draws chart pages and finds the stitch grid
  library.py                      the patterns kept on this computer, with progress
  resources/chart.js              the Patterns screen
  links.py                        which links open in the browser
  resources/ui.html               all screens and logic
  resources/app.css               style overrides and accessibility styles
  resources/data.json             colour data for all four brands
  resources/ratchet/              Ratchet CSS, icon font and licence
.github/workflows/release.yml     builds and publishes releases
.github/workflows/tests.yml       runs the tests on every push
tests/                            automated tests (see Tests below)
NOTICE.md                         licences of everything bundled
```

## Run it

You need Python 3.13. Python 3.15 is not supported yet.

```
python3.13 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate
pip install briefcase
briefcase dev                   # run from source
```

To build a package for your own machine: `briefcase create`, `briefcase build`, `briefcase package --adhoc-sign` (Mac) or `briefcase package -p zip` (Windows). Briefcase only builds Windows apps on Windows and Mac apps on a Mac, which is why releases are built on GitHub.

## Try the interface in a browser

Quicker than rebuilding the app. From the repository folder, with the virtual environment active:

```
python -I -c "
import sys
sys.path.insert(0, 'src')
from floss_matcher.page import build_page
open('page.html', 'w').write(build_page())"
python -m http.server 8765 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8765/page.html`. Saving to disk only happens inside the real app, but everything else works.

## Tests

```
pip install -r requirements-dev.txt
python -m playwright install chromium      # once; locally the tests use Google Chrome if it is installed
python -m pytest tests
```

The suite runs in about a minute and also runs on every push (`.github/workflows/tests.yml`). Browser tests are skipped, not failed, if no browser can be started.

| File | What it protects |
| --- | --- |
| `test_store.py` | The save file. Old and new formats load without losing, changing or reordering a thread; bad values are repaired, never dropped. |
| `test_data_and_page.py` | Colour data is complete and valid; the page cannot be broken by text a user typed; every source is credited; the project is GPL-3.0 throughout. |
| `test_pdf_import.py` | Thread keys are found in pattern PDFs, and grid numbers and page numbers are not mistaken for threads. |
| `test_library.py` | Adding a chart PDF: grid and key matching, saved progress, safe deletion. |
| `test_browser_palettes.py` | Making palettes; marking, undoing and counting stitches on a chart. |
| `test_links.py` | Source links are real, safe, and open in the browser rather than inside the app. |
| `test_browser_maths.py` | CIEDE2000 against the 27 published reference pairs, sRGB to Lab, and the closeness words. |
| `test_browser_lookup.py` | Finding threads: leading zeros, case, numbers shared between brands, hex colours. |
| `test_browser_collection.py` | Adding, skein counts, newest-first ordering, CSV export and import, and that what the page saves is what Python reads back. |
| `test_browser_organise.py` | Box layouts (every thread gets its own place), overwrite warning, undo, pattern checking and removal. |
| `test_browser_stash_controls.py` | Export and Remove all at the top, with a confirmation and undo. |
| `test_browser_quality.py` | At 320, 375 and 1280 px: no sideways scrolling, no console errors, named controls, 44 px tap targets, contrast, keyboard use, pop-up hints, colour picker, British spelling. |

Still checked by hand, because they need a person or a real device: how the app looks in the installed Mac or Windows window, the save dialogs, and opening links in the system browser.

When you fix a bug, add a test that fails without the fix. The page-assembly test above exists because a pattern name containing `</script>` once broke the saved page.

Adding to the tests is welcome, especially anywhere the suite does not look yet.

## Colour data

Please keep `data.json` honest about where values come from, and credit every source on the **About** tab in `ui.html` and in `LICENSE`.

- DMC, Cosmo, Madeira and Anchor values come from the sources listed on the About tab. Several are GPL-3.0, and the whole project is released under GPL-3.0 to match.
- Do not add data whose licence you haven't checked. If a source has no licence, say so on the About tab.
- Entry format: `dmc`/`cosmo`/`madeira` are `[code, hex, name]`. `anchor` is `[code, hex, DMC equivalents, name, measured]`.
- Codes with leading zeros (such as Madeira `0101`) are stored with the zero. Lookups ignore leading zeros.

## Releases

1. Change `version` in `pyproject.toml` and commit.
2. Tag and push: `git tag v0.1.2 && git push --tags`.
3. GitHub builds Windows and Mac packages and attaches them to a new release (`.github/workflows/release.yml`).

The Mac build is ad-hoc signed and the Windows build is unsigned, so both show a warning on first launch. Proper signing needs an Apple Developer ID and a Windows code-signing certificate.

## Licence of contributions

The project is GPL-3.0 (see `LICENSE`). By sending a change you agree that it is released under the same licence. New Python files should start with `# SPDX-License-Identifier: GPL-3.0-only`.

## Before you commit

- Do not commit `build/`, `dist/`, `.briefcase/` or anyone's `collection.json`.
- If you fork the project, change `author`, `author_email` and `url` in `pyproject.toml` to your own details.
- Keep the look: square corners, no gradients, plain old-style mobile layout.

## Phones and tablets (work in progress)

The project has Android and iOS targets in `pyproject.toml`.

```bash
briefcase create android && briefcase build android && briefcase run android   # needs no extra install: Briefcase fetches the JDK and Android SDK
briefcase create iOS && briefcase build iOS && briefcase run iOS               # needs the full Xcode app, on a Mac
```

- The Android build runs on an emulator, including adding a pattern from a PDF. It has not been tried on a real phone.
- Android builds are Arm only, because `pypdfium2` has no x86_64 Android package.
- Toga has no file dialog on Android, so `android_picker.py` asks Android's own file chooser for the PDF. iOS can't add patterns yet.
- iOS has not been built: it needs full Xcode, not just the command line tools.
- Toga has no file dialogs on phones, so CSV import and export are hidden on phones (the page is told with `build_page(..., mobile=True)`). A share-sheet export would replace them.
- Desktop windows 900 px wide or more get a side menu and results in columns (`@media (min-width:900px)` at the end of `app.css`). Below that you get the phone layout.
