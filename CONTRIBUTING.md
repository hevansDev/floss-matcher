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
  resources/ui.html               all screens and logic
  resources/app.css               style overrides and accessibility styles
  resources/data.json             colour data for all four brands
  resources/ratchet/              Ratchet CSS, icon font and licence
.github/workflows/release.yml     builds and publishes releases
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
import json, sys
sys.path.insert(0, 'src')
from floss_matcher.app import EMPTY
from floss_matcher.page import build_page
open('page.html', 'w').write(build_page(EMPTY))"
python -m http.server 8765 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8765/page.html`. Saving to disk only happens inside the real app, but everything else works.

## Testing

There is no automated test suite yet. Before sending a change, check by hand:

- **Run the page** as above and click through every tab at about 320 px and 375 px wide, and on a desktop width. Nothing should scroll sideways.
- **Look for console errors** in your browser's developer tools.
- **Saved data must survive.** Changes to the save format (`normalise()` in `app.py`) must read old files without losing or reordering any thread. Test with a copy of a real `collection.json`, never your only copy.
- **Accessibility:** every button and field needs a name, text must have enough contrast, tap targets should be at least 44 px, and everything must work from the keyboard.
- **Wording:** use British English and cross stitch terms ("stash", "skein", "bobbin", "shade"). In this app "chart" means a pattern, not a conversion table.

Adding real tests is a welcome contribution, especially for the colour maths (CIEDE2000), code lookup (leading zeros, ambiguous numbers) and the save-file migration.

## Colour data

Please keep `data.json` honest about where values come from, and credit every source on the **Sources** tab in `ui.html` and in `LICENSE`.

- DMC, Cosmo, Madeira and Anchor values come from the sources listed on the Sources tab. Several are GPL-3.0, which is why the app as a whole is treated as GPL-3.0.
- Do not add data whose licence you haven't checked. If a source has no licence, say so on the Sources tab.
- Entry format: `dmc`/`cosmo`/`madeira` are `[code, hex, name]`. `anchor` is `[code, hex, DMC equivalents, name, measured]`.
- Codes with leading zeros (such as Madeira `0101`) are stored with the zero. Lookups ignore leading zeros.

## Releases

1. Change `version` in `pyproject.toml` and commit.
2. Tag and push: `git tag v0.1.2 && git push --tags`.
3. GitHub builds Windows and Mac packages and attaches them to a new release (`.github/workflows/release.yml`).

The Mac build is ad-hoc signed and the Windows build is unsigned, so both show a warning on first launch. Proper signing needs an Apple Developer ID and a Windows code-signing certificate.

## Before you commit

- Do not commit `build/`, `dist/`, `.briefcase/` or anyone's `collection.json`.
- The `author`, `author_email` and `url` fields in `pyproject.toml` are placeholders. Replace them before publishing to a store.
- Keep the look: square corners, no gradients, plain old-style mobile layout.
