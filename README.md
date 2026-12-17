# Floss Matcher (BeeWare)

Compare a DMC or Anchor thread (or any hex colour) against all DMC and Anchor shades, and rank several candidate colours against a target. UI is a Toga WebView styled with Ratchet 2 (MIT), corners squared.

    python3.13 -m venv venv && source venv/bin/activate
    pip install briefcase
    briefcase dev            # run now
    briefcase create && briefcase build && briefcase run   # packaged app

Placeholders in pyproject.toml (`bundle`, `url`, `author`, `author_email`) should be replaced before distributing.
