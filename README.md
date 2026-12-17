# Floss Matcher (BeeWare)

Compare a DMC or Anchor thread (or any hex colour) against all DMC and Anchor shades, and rank several candidate colours against a target. UI is a Toga WebView styled with Ratchet 2 (MIT), corners squared.

    python3.13 -m venv venv && source venv/bin/activate
    pip install briefcase
    briefcase dev            # run now
    briefcase create && briefcase build && briefcase run   # packaged app

## Downloads

Pushing a tag such as `v0.1.1` builds the app on GitHub for Windows and macOS and attaches both files to a release (see the **Releases** page).

- **Windows:** download the `-windows.zip`, right-click it, choose Extract All, then open `Floss Matcher.exe`. If Windows shows "protected your PC", choose More info, then Run anyway. The app needs Microsoft WebView2, which comes with Windows 11 and recent Windows 10.
- **Mac:** download the `-macOS.dmg` and drag the app to Applications. The app is not signed with an Apple Developer ID, so the first time, right-click it and choose Open.

To make a release: change `version` in `pyproject.toml`, commit, then `git tag v0.1.1 && git push --tags`.

Placeholders in pyproject.toml (`bundle`, `url`, `author`, `author_email`) should be replaced before distributing.
