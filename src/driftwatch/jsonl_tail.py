"""Repair the last line of an append-only JSONL file after a hard stop.

A kill, crash or power loss during a write can leave the final line torn (half a record,
possibly cut inside a multi-byte UTF-8 character) or complete but missing its newline.
Appending to such a file glues the next record onto it, so call this before appending.

It assumes exclusive access: one writer per file (one runner per output directory).
Run alongside another writer, it could truncate a record that writer had just finished.
"""

from __future__ import annotations

import json
from pathlib import Path

_CHUNK = 64 * 1024


def repair_tail(path: Path) -> str:
    """Make ``path`` end on a newline. Returns "ok", "newline-added" or "torn-dropped"."""

    if not path.exists():
        return "ok"
    with path.open("r+b") as handle:
        handle.seek(0, 2)
        size = handle.tell()
        if size == 0:
            return "ok"
        handle.seek(size - 1)
        if handle.read(1) == b"\n":
            return "ok"
        # Scan backwards for the start of the last line.
        cut, pos = 0, size
        while pos > 0:
            step = min(_CHUNK, pos)
            pos -= step
            handle.seek(pos)
            index = handle.read(step).rfind(b"\n")
            if index >= 0:
                cut = pos + index + 1
                break
        handle.seek(cut)
        tail = handle.read(size - cut)
        try:
            json.loads(tail.decode("utf-8"))
        except ValueError:  # torn record (UnicodeDecodeError is a ValueError): redo that work
            handle.truncate(cut)
            return "torn-dropped"
        handle.seek(size)
        handle.write(b"\n")
        return "newline-added"
