# Changelog

## v1.1.0

### New
- **TMDB** is now the default source for movies and series (Media DB 0.10). Seasons can be imported as their own notes into `Media DB/seasons/`.
- **Links on every note:** TMDB, IMDb and Letterboxd for movies; TMDB/IMDb for series; Open Library and Goodreads for books. Add your own via `_scripts/custom/note-links.js`.
- **New note header:** poster, details, status and links are rendered by `_scripts/media-note.js`, so later improvements also apply to existing notes.
- **Update notifications** on the dashboard and an **updater** (`update.sh`) that replaces only starter files and backs up what it replaces.
- **Scripts:** `scripts/omdb-to-tmdb.py` (move OMDb notes to TMDB ids, repair dates) and `scripts/letterboxd-import.py` (watched history and ratings from a Letterboxd export).

### Changed
- Media DB plugin 0.8.0 → 0.10.0 — API keys are now kept in Obsidian's secret storage instead of `data.json`. **Requires Obsidian 1.13+.**
- One rule for "done" everywhere: an item counts as watched/read when it is checked **or** has a personal rating (dashboard and Bases used to disagree).
- Dashboard logic moved to `_scripts/media-dashboard.js`; `dashboard.md` is now short and safe to customize.
- Series file names use the English title (TMDB's original title can be in any script).
- Templates rewritten; the game template no longer shows series fields.

### Fixed
- Date format `MM-DD-YYYYY` produced dates like `04-20-02007`; now `YYYY-MM-DD`.
- Broken "📋 Watchlist" link at the top of the dashboard.
- Series watch list ignored the `watched` checkbox, so watched series showed up in both lists.
- Series template failed on `studios` (the property is `studio`) and referenced a non-existent `release_date`.
- Book template showed `true`/`false` as release date.
- Leftover/unused properties in the Bases (`cover`, `rating`, `director` on series, empty formulas).
- README: wrong Templater link, example vault link, template file names; plugin table now lists all included plugins.

### Upgrading from v1.0.0
1. Run the updater (see README → Updating). Your dashboard, templates and lists are kept; compare them with the new versions and copy over what you like, or use `--overwrite-seeds`.
2. In **Settings → Media DB**: set the date format to `YYYY-MM-DD` and add a TMDB access token.
3. Optional: `scripts/omdb-to-tmdb.py` to move existing notes to TMDB and repair their dates.

## v1.0.0

Initial release.
