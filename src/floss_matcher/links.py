# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Hugh Evans
"""Which links open in the user's browser instead of inside the app window."""
from urllib.parse import urlparse

APP_HOST = "floss-matcher.invalid"


def opens_in_browser(url: str) -> bool:
    """True for web links to other sites. The app's own page, and anything that is
    not plain http(s) (javascript:, file:, data:), stays inside the app or is refused."""
    u = urlparse(url)
    return u.scheme in ("http", "https") and bool(u.hostname) and u.hostname != APP_HOST
