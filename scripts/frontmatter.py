"""Minimal, dependency-free helpers to read and edit top-level scalar keys in
the YAML frontmatter of Media DB notes.

Only simple `key: value` lines at the top level are touched; lists, nested
values and the note body are left exactly as they are, so edits stay small
and reviewable in git.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

_KEY_RE = re.compile(r"^([A-Za-z_][\w-]*):(?:[ \t]*(.*))?$")


def split(text: str) -> tuple[list[str], str] | None:
    """Return (frontmatter lines, rest) or None if the note has no frontmatter."""
    lines = text.split("\n")
    start = 0
    while start < len(lines) and lines[start].strip() == "":
        start += 1
    if start >= len(lines) or lines[start].strip() != "---":
        return None
    for end in range(start + 1, len(lines)):
        if lines[end].strip() == "---":
            return lines[: end + 1], "\n".join(lines[end + 1 :])
    return None


def _parse_scalar(raw: str):
    raw = raw.strip()
    if raw == "":
        return None
    if raw[0] in "\"'" and raw[-1] == raw[0] and len(raw) >= 2:
        inner = raw[1:-1]
        return json.loads(raw) if raw[0] == '"' else inner.replace("''", "'")
    low = raw.lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("null", "~"):
        return None
    try:
        return int(raw) if re.fullmatch(r"-?\d+", raw) else float(raw)
    except ValueError:
        return raw


def get_value(fm: list[str], key: str):
    for line in fm[1:-1]:
        m = _KEY_RE.match(line)
        if m and m.group(1) == key:
            return _parse_scalar(m.group(2) or "")
    return None


def format_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(int(value)) if isinstance(value, float) and value.is_integer() else str(value)
    if value is None:
        return '""'
    s = str(value)
    needs_quotes = (
        s == ""
        or re.search(r": | #|:$", s)
        or re.match(r"[\[\]{},&*!|>'\"%@`#\-?:\s]", s)
        or s != s.strip()
        or re.fullmatch(r"(true|false|yes|no|null|~|-?\d+(\.\d+)?)", s, re.I)
    )
    if needs_quotes:
        return json.dumps(s, ensure_ascii=False)
    return s


def set_value(fm: list[str], key: str, value, after: str | None = None) -> bool:
    """Set a top-level scalar key. Returns True if the frontmatter changed."""
    new_line = f"{key}: {format_value(value)}"
    for i, line in enumerate(fm[1:-1], start=1):
        m = _KEY_RE.match(line)
        if m and m.group(1) == key:
            if line == new_line:
                return False
            fm[i] = new_line
            return True
    pos = len(fm) - 1
    if after:
        for i, line in enumerate(fm[1:-1], start=1):
            m = _KEY_RE.match(line)
            if m and m.group(1) == after:
                pos = i + 1
                # skip continuation lines (list items / indented values)
                while pos < len(fm) - 1 and (fm[pos].startswith((" ", "\t", "-")) and not _KEY_RE.match(fm[pos])):
                    pos += 1
                break
    fm.insert(pos, new_line)
    return True


def read(path: Path) -> tuple[list[str], str] | None:
    return split(path.read_text(encoding="utf-8"))


def write(path: Path, fm: list[str], rest: str) -> None:
    path.write_text("\n".join(fm) + "\n" + rest, encoding="utf-8")


def notes(folder: Path):
    """Yield markdown files in a folder (recursively), sorted by name."""
    if folder.is_dir():
        yield from sorted(p for p in folder.rglob("*.md") if not any(part.startswith(".") for part in p.parts))
