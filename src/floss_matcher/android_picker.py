# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Hugh Evans
"""Choosing a PDF on Android, where Toga has no file dialog of its own."""

import asyncio
import os
import shutil
from pathlib import Path


async def pick_pdf(app, folder):
    """Ask Android's file chooser for a PDF and copy it into ``folder``. None if you back out."""
    from android.app import Activity
    from android.content import Intent
    from android.provider import OpenableColumns

    intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
    intent.addCategory(Intent.CATEGORY_OPENABLE)
    intent.setType("application/pdf")
    chosen = asyncio.get_running_loop().create_future()

    def done(code, data):
        if not chosen.done():
            chosen.set_result(data.getData() if code == Activity.RESULT_OK and data else None)

    app._impl.start_activity(intent, on_complete=done)
    uri = await chosen
    if uri is None:
        return None

    resolver = app._impl.native.getContentResolver()
    name = "pattern.pdf"
    cursor = resolver.query(uri, None, None, None, None)
    if cursor:
        if cursor.moveToFirst():
            column = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            if column >= 0:
                name = cursor.getString(column) or name
        cursor.close()
    return copy_in(resolver.openFileDescriptor(uri, "r").detachFd(), folder, name)


def copy_in(fd, folder, name):
    """Copy an open file into ``folder``, keeping only the file part of its name."""
    safe = Path(str(name)).name or "pattern.pdf"
    folder = Path(folder)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    target = folder / safe
    with os.fdopen(fd, "rb") as source, open(target, "wb") as copy:
        shutil.copyfileobj(source, copy)
    return target
