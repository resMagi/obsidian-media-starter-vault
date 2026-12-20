#!/usr/bin/env python3
"""Move movie and series notes imported from OMDb over to TMDB IDs.

For every note with `dataSource: OMDbAPI` and an IMDb id (tt…), the script
asks TMDB which entry belongs to that IMDb id and then rewrites only:

    id          → TMDB id
    dataSource  → TMDBMovieAPI / TMDBSeriesAPI
    url         → https://www.themoviedb.org/…
    imdbId      → the old IMDb id (kept for IMDb/Letterboxd links)

It also repairs dates written by the old `MM-DD-YYYYY` date format
(`04-20-02007` → `2007-04-20`) in premiere / airedFrom / airedTo. That part
needs no TMDB token.

Your own fields (watched, personalRating, lastWatched, review, notes, …) are
never touched. Nothing is written unless you pass --apply; commit or back up
your vault first.

Usage:
    export TMDB_TOKEN="<TMDB API Read Access Token>"   # themoviedb.org → Settings → API
    python3 scripts/omdb-to-tmdb.py vault             # dry run
    python3 scripts/omdb-to-tmdb.py vault --apply

Without a token only the date repair runs.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontmatter as fmx  # noqa: E402

API = "https://api.themoviedb.org/3"
OLD_DATE = re.compile(r"^(\d{2})-(\d{2})-0?(\d{4})$")
DATE_KEYS = ("premiere", "airedFrom", "airedTo")


def tmdb_find(imdb_id: str, token: str | None, api_key: str | None) -> dict:
    params = {"external_source": "imdb_id"}
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    else:
        params["api_key"] = api_key or ""
    url = f"{API}/find/{urllib.parse.quote(imdb_id)}?{urllib.parse.urlencode(params)}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as res:
                return json.load(res)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            if e.code in (401, 403):
                sys.exit("TMDB rejected the token. Use the 'API Read Access Token' from themoviedb.org → Settings → API.")
            raise
    return {}


def fix_dates(fm: list[str]) -> list[str]:
    changes = []
    for key in DATE_KEYS:
        value = fmx.get_value(fm, key)
        m = OLD_DATE.match(str(value)) if value is not None else None
        if m:
            month, day, year = m.groups()
            new = f"{year}-{month}-{day}"
            fmx.set_value(fm, key, new)
            changes.append(f"{key} {value} → {new}")
    return changes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("vault", type=Path, help="vault folder (the one containing 'Media DB')")
    ap.add_argument("--apply", action="store_true", help="write changes (default: dry run)")
    ap.add_argument("--movies", default="Media DB/movies", help="movie folder inside the vault")
    ap.add_argument("--series", default="Media DB/series", help="series folder inside the vault")
    args = ap.parse_args()

    token = os.environ.get("TMDB_TOKEN")
    api_key = os.environ.get("TMDB_API_KEY")
    if not (token or api_key):
        print("No TMDB_TOKEN set: only repairing old date formats.\n")

    stats = {"remapped": 0, "dates": 0, "not_found": 0, "skipped": 0}
    not_found = []

    for folder, kind in ((args.movies, "movie"), (args.series, "series")):
        for path in fmx.notes(args.vault / folder):
            parsed = fmx.read(path)
            if not parsed:
                continue
            fm, rest = parsed
            changes = fix_dates(fm)
            if changes:
                stats["dates"] += 1

            note_id = str(fmx.get_value(fm, "id") or "")
            if (token or api_key) and fmx.get_value(fm, "dataSource") == "OMDbAPI" and note_id.startswith("tt"):
                data = tmdb_find(note_id, token, api_key)
                hits = data.get("movie_results" if kind == "movie" else "tv_results") or []
                if not hits:  # OMDb sometimes files mini-series as movies and vice versa
                    hits = data.get("tv_results" if kind == "movie" else "movie_results") or []
                if hits:
                    tmdb_id = str(hits[0]["id"])
                    is_tv = "first_air_date" in hits[0] or hits[0].get("media_type") == "tv"
                    fmx.set_value(fm, "imdbId", note_id, after="id")
                    fmx.set_value(fm, "id", tmdb_id)
                    fmx.set_value(fm, "dataSource", "TMDBSeriesAPI" if is_tv else "TMDBMovieAPI")
                    fmx.set_value(fm, "url", f"https://www.themoviedb.org/{'tv' if is_tv else 'movie'}/{tmdb_id}")
                    changes.append(f"id {note_id} → TMDB {tmdb_id}")
                    stats["remapped"] += 1
                else:
                    not_found.append(path.relative_to(args.vault))
                    stats["not_found"] += 1
                time.sleep(0.05)
            elif not changes:
                stats["skipped"] += 1

            if changes:
                print(f"{path.relative_to(args.vault)}: " + "; ".join(changes))
                if args.apply:
                    fmx.write(path, fm, rest)

    print()
    print(f"{stats['remapped']} notes moved to TMDB, {stats['dates']} with repaired dates, "
          f"{stats['not_found']} not found on TMDB, {stats['skipped']} unchanged.")
    for p in not_found:
        print(f"  not found: {p}")
    if not args.apply:
        print("\nDry run — nothing written. Re-run with --apply to save these changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
