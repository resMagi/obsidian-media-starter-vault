#!/usr/bin/env python3
"""Sync your Letterboxd history into the movie notes of the vault.

Letterboxd has no public API, but it lets you export your data:
letterboxd.com → Settings → Import & Export → Export your data. Pass the
downloaded .zip (or the unzipped folder) to this script.

For every film you logged on Letterboxd that already has a note in the vault
(matched by title + year), the script sets:

    watched: true
    lastWatched     the latest diary date (only if newer than the note's)
    personalRating  your Letterboxd stars × 2 (4.5★ → 9), only where the note
                    has no rating yet, unless you pass --overwrite-ratings

Films without a note are listed at the end (watched and watchlist), so you
can import them with Media DB first and run the script again.

Nothing is written unless you pass --apply; commit or back up your vault first.

Usage:
    python3 scripts/letterboxd-import.py ~/Downloads/letterboxd-export.zip vault
    python3 scripts/letterboxd-import.py ~/Downloads/letterboxd-export.zip vault --apply
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fmx  # noqa: E402


class Export:
    def __init__(self, path: Path):
        self.path = path
        self.zip = zipfile.ZipFile(path) if path.is_file() else None

    def rows(self, name: str) -> list[dict]:
        if self.zip:
            match = [n for n in self.zip.namelist() if n.rsplit("/", 1)[-1] == name]
            if not match:
                return []
            text = self.zip.read(match[0]).decode("utf-8-sig")
        else:
            f = self.path / name
            if not f.exists():
                return []
            text = f.read_text(encoding="utf-8-sig")
        return list(csv.DictReader(io.StringIO(text)))


def norm(title: str) -> str:
    t = unicodedata.normalize("NFKD", str(title)).encode("ascii", "ignore").decode().lower()
    t = t.replace("&", "and")
    t = re.sub(r"^(the|a|an)\s+", "", t)
    return re.sub(r"[^a-z0-9]+", "", t)


def stars_to_rating(stars: str) -> float | None:
    try:
        value = float(stars) * 2
    except (TypeError, ValueError):
        return None
    return int(value) if value.is_integer() else value


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", type=Path, help="Letterboxd export .zip or unzipped folder")
    ap.add_argument("vault", type=Path, help="vault folder (the one containing 'Media DB')")
    ap.add_argument("--apply", action="store_true", help="write changes (default: dry run)")
    ap.add_argument("--overwrite-ratings", action="store_true", help="replace ratings that already exist in the vault")
    ap.add_argument("--movies", default="Media DB/movies", help="movie folder inside the vault")
    args = ap.parse_args()

    export = Export(args.export)

    # ── Collect Letterboxd data per film ──────────────────────────────────
    films: dict[tuple[str, str], dict] = {}

    def film(row: dict) -> dict:
        key = (norm(row.get("Name", "")), str(row.get("Year", "")).strip())
        return films.setdefault(key, {"name": row.get("Name", ""), "year": key[1], "uri": row.get("Letterboxd URI", ""),
                                      "watched": False, "rating": None, "last": "", "watchlist": False})

    for row in export.rows("watched.csv"):
        film(row)["watched"] = True
    for row in export.rows("diary.csv"):
        f = film(row)
        f["watched"] = True
        date = (row.get("Watched Date") or row.get("Date") or "").strip()
        if date > f["last"]:
            f["last"] = date
            if f["rating"] is None or not f.get("rated_in_ratings_csv"):
                f["rating"] = stars_to_rating(row.get("Rating")) or f["rating"]
    for row in export.rows("ratings.csv"):
        f = film(row)
        f["watched"] = True
        f["rating"] = stars_to_rating(row.get("Rating"))
        f["rated_in_ratings_csv"] = True
    for row in export.rows("watchlist.csv"):
        film(row)["watchlist"] = True

    if not films:
        print(f"No Letterboxd CSV files found in {args.export}.", file=sys.stderr)
        return 1

    # ── Index vault notes by title + year ─────────────────────────────────
    index: dict[tuple[str, str], Path] = {}
    for path in fmx.notes(args.vault / args.movies):
        parsed = fmx.read(path)
        if not parsed:
            continue
        fm, _ = parsed
        year = str(fmx.get_value(fm, "year") or "").strip()
        for key in ("title", "englishTitle"):
            title = fmx.get_value(fm, key)
            if title:
                index.setdefault((norm(title), year), path)

    def lookup(key: tuple[str, str]) -> Path | None:
        if key in index:
            return index[key]
        if key[1].isdigit():  # release years differ by one surprisingly often
            for y in (int(key[1]) - 1, int(key[1]) + 1):
                if (key[0], str(y)) in index:
                    return index[(key[0], str(y))]
        return None

    # ── Apply ─────────────────────────────────────────────────────────────
    updated, unchanged = 0, 0
    missing_watched, missing_watchlist = [], []
    for key, f in sorted(films.items(), key=lambda kv: kv[1]["name"].lower()):
        path = lookup(key)
        if not path:
            (missing_watched if f["watched"] else missing_watchlist).append(f)
            continue
        if not f["watched"]:
            continue
        fm, rest = fmx.read(path)
        changes = []
        if fmx.get_value(fm, "watched") is not True:
            fmx.set_value(fm, "watched", True)
            changes.append("watched")
        current_last = str(fmx.get_value(fm, "lastWatched") or "")
        if f["last"] and f["last"] > current_last:
            fmx.set_value(fm, "lastWatched", f["last"], after="watched")
            changes.append(f"lastWatched {f['last']}")
        current_rating = fmx.get_value(fm, "personalRating")
        has_rating = isinstance(current_rating, (int, float)) and not isinstance(current_rating, bool) and current_rating > 0
        if f["rating"] is not None and (not has_rating or args.overwrite_ratings) and current_rating != f["rating"]:
            fmx.set_value(fm, "personalRating", f["rating"], after="lastWatched")
            changes.append(f"personalRating {f['rating']}")
        if changes:
            updated += 1
            print(f"{path.relative_to(args.vault)}: " + ", ".join(changes))
            if args.apply:
                fmx.write(path, fm, rest)
        else:
            unchanged += 1

    print()
    print(f"{updated} notes updated, {unchanged} already up to date.")
    for title, items in (("Watched on Letterboxd but no note in the vault", missing_watched),
                         ("On your Letterboxd watchlist but no note in the vault", missing_watchlist)):
        if items:
            print(f"\n{title} ({len(items)}):")
            for f in items:
                print(f"  - {f['name']} ({f['year']})  {f['uri']}")
    if missing_watched or missing_watchlist:
        print("\nImport these with Media DB (search by title), then run this script again.")
    if not args.apply:
        print("\nDry run — nothing written. Re-run with --apply to save these changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
