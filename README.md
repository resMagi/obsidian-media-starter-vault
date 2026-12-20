# 🎬 obsidian-media-starter-vault

> A focused Obsidian starter vault for tracking your personal media history — films, series, books and more.

[![Reddit](https://img.shields.io/badge/r%2FObsidianMD-discuss-FF4500?style=flat&logo=reddit&logoColor=white)](https://www.reddit.com/r/ObsidianMD)
[![Obsidian Forum](https://img.shields.io/badge/Obsidian%20Forum-discuss-7C3AED?style=flat&logo=obsidian&logoColor=white)](https://forum.obsidian.md)
[![GitHub Release](https://img.shields.io/github/v/release/resMagi/obsidian-media-starter-vault?style=flat&color=4CAF50)](https://github.com/resMagi/obsidian-media-starter-vault/releases)

![Dashboard](assets/dashboard.png)

---

## Why this vault?

I've tried tracking my media consumption in different ways — OneNote, Letterboxd, Goodreads. They all work, but none of them gave me the flexibility I wanted. I couldn't add my own notes or structure things my way.
Since I already live in Obsidian, building a media tracker there was the natural next step. When I went looking for a ready-made starter vault I only found tutorials — so after building my own, I decided to share it.
This vault gives you full control over how you track, review and reflect on the media you consume.

[Example Vault](https://github.com/resMagi/obsidian-media-vault)

---

## Features

- 📥 **One-click media import** via the Media DB plugin — search for a title and it lands in your vault with metadata, poster and more. Movies and series come from **TMDB** (the database Jellyfin, Letterboxd and many others use), books from Open Library.
- 🗂️ **Seasons** — import single seasons of a series as their own notes (TMDB).
- 📋 **Watch list, read list and history** — displayed via Obsidian Bases
- ✅ **Automatic watched tracking** — mark an item as watched or give it a personal rating and it moves to your history automatically
- 🎨 **Custom dashboard** — your watchlist per genre, top rated media and stats at a glance
- 🔗 **Links on every note** — TMDB, IMDb and Letterboxd (movies), Open Library and Goodreads (books)
- 🍿 **Letterboxd import** — bring your watched history and ratings over from a Letterboxd export
- ⬆️ **Update notifications** — the dashboard tells you when a new release is out; one command updates the starter files without touching your notes

---

## Used Plugins

| Plugin | Purpose |
|--------|---------|
| [Media DB](https://github.com/mProjectsCode/obsidian-media-db-plugin) | Fetch media metadata from TMDB, Open Library and other APIs |
| [Dataview](https://github.com/blacksmithgu/obsidian-dataview) | Power the dashboard and the note headers |
| [Templater](https://github.com/SilentVoid13/Templater) | Apply the note templates on import |
| [Table of Contents](https://github.com/hipstersmoothie/obsidian-plugin-toc) | Table of contents for longer notes |

All plugins are included in the vault. Requires **Obsidian 1.13 or newer** (Media DB 0.10).

---

## Setup

### 1. Get the vault

**Option A — download:** grab the `Source code (zip)` of the [latest release](https://github.com/resMagi/obsidian-media-starter-vault/releases/latest) and unzip it.

**Option B — your own git repo** (recommended if you want version history). Create a new empty (private) repo, then:
```bash
git clone https://github.com/resMagi/obsidian-media-starter-vault.git my-media-vault
cd my-media-vault
git remote set-url origin https://github.com/YOUR_USERNAME/my-media-vault.git
git push -u origin main
```

### 2. Open as vault in Obsidian

Open Obsidian → **Open folder as vault** → select the `vault` folder (you can rename it).

### 3. Enable community plugins

Go to **Settings → Community plugins → Turn on community plugins**. The required plugins are already included — no need to install them manually.

### 4. Enable CSS snippets

Go to **Settings → Appearance → CSS snippets** and enable:
- `full-width`
- `media-dashboard`

### 5. Add your TMDB access token

1. Create a free account at [themoviedb.org](https://www.themoviedb.org/signup) and request an API key under **Settings → API**.
2. Copy the **API Read Access Token** (the long one, not the short "API Key").
3. In Obsidian go to **Settings → Media DB → TMDB access token** and add it.

Media DB stores the token in Obsidian's secret storage, not in the vault files, so it never ends up in git.

> Prefer OMDb? It is still available: remove `movie` and `series` from *Settings → Media DB → OMDb API → disabled media types* and add an [OMDb key](https://www.omdbapi.com/apikey.aspx).

### 6. Start tracking

Click the Media DB ribbon icon or press `Cmd/Ctrl + P` → *Media DB: Add new Media DB entry* and search for a title. It is added to the right folder with full metadata.

![Add Movie Example](assets/add_movie_example.gif)

---

## How Watched Tracking Works

Every media note has two key properties:

- **`watched`** (books: **`read`**) — check it once you're done
- **`personalRating`** — your rating, e.g. `8.5`

Either one moves the entry from your watch list into your history — in the Bases lists and on the dashboard alike. No manual sorting needed.

![Movie Watched Example](assets/movie_watched_example.gif)

---

## Updating

When a new release is out, the dashboard shows a banner with a **Copy update command** button. Close Obsidian and paste the command into a terminal (macOS/Linux, or Git Bash on Windows):

```bash
curl -fsSL https://raw.githubusercontent.com/resMagi/obsidian-media-starter-vault/main/update.sh | bash -s -- "/path/to/your/vault"
```

What the update does — listed in [`vault/_scripts/starter-manifest.txt`](vault/_scripts/starter-manifest.txt):

- **Replaces** starter files: plugins, CSS snippets and the scripts in `_scripts/`. Your previous copies are saved to `.starter-backup/` inside the vault.
- **Adds** missing dashboard, templates, lists and settings, but **never overwrites** your versions of them. Files that differ from the release are listed so you can compare (or re-run with `--overwrite-seeds`).
- **Never touches** your notes in `Media DB/`, or anything in `_scripts/custom/`.

Add `--dry-run` to see what would change first.

---

## Coming from OMDb (vaults before v1.1.0)

Older vaults imported movies and series from OMDb, and had a date-format bug (`04-20-02007`). The migration script fixes both:

```bash
export TMDB_TOKEN="<your TMDB API Read Access Token>"
python3 scripts/omdb-to-tmdb.py /path/to/vault           # dry run: shows what would change
python3 scripts/omdb-to-tmdb.py /path/to/vault --apply
```

It looks up the TMDB entry for every IMDb id and switches `id`, `dataSource` and `url` over to TMDB, keeping the IMDb id as `imdbId`. Your own properties (watched, rating, review, notes) are not touched. Without a token, only the dates are repaired.

Then update your settings once: **Settings → Media DB → Date format** → `YYYY-MM-DD`, and add your TMDB token as in step 5. If you kept your OMDb key in the plugin settings, Media DB 0.10 offers to move it into Obsidian's secret storage on first start.

---

## Letterboxd Import

Letterboxd has no public API, but you can export your data: **letterboxd.com → Settings → Import & Export → Export your data**.

```bash
python3 scripts/letterboxd-import.py ~/Downloads/letterboxd-export.zip /path/to/vault           # dry run
python3 scripts/letterboxd-import.py ~/Downloads/letterboxd-export.zip /path/to/vault --apply
```

For every film that already has a note, it sets `watched`, `lastWatched` (from your diary) and `personalRating` (stars × 2; existing ratings are kept unless you pass `--overwrite-ratings`). Films without a note — watched or on your Letterboxd watchlist — are listed so you can import them with Media DB and run the script again.

---

## Customizing

- **Dashboard, templates, lists:** edit them freely — updates never overwrite them.
- **Note header:** every note renders its poster, details and links through `_scripts/media-note.js`, so improvements in updates apply to existing notes too.
- **Your own links on notes:** create `_scripts/custom/note-links.js`. It receives `{ page, links }` — push `[label, url]` pairs onto `links`:

  ```js
  // _scripts/custom/note-links.js
  if (input.page.type === "movie") {
    input.links.push(["JustWatch", `https://www.justwatch.com/us/search?q=${encodeURIComponent(input.page.title)}`])
  }
  ```

  Files in `_scripts/custom/` are yours; updates never touch them.

---

## Vault Structure

```
obsidian-media-starter-vault/   ← repo root
├── vault/                      ← open this as your Obsidian vault
│   ├── .obsidian/
│   │   ├── plugins/            # Community plugins (pre-configured)
│   │   └── snippets/           # CSS snippets (full-width, media-dashboard)
│   ├── Media DB/
│   │   ├── movies/             # One note per movie
│   │   ├── series/             # One note per series
│   │   ├── seasons/            # One note per season (optional)
│   │   └── books/              # One note per book
│   ├── _scripts/               # Dashboard + note header scripts, update manifest
│   │   └── custom/             # Your own extensions (create it when needed)
│   ├── _templates/             # _movie, _series, _season, _book, _game
│   ├── lists/                  # Obsidian Bases views
│   └── dashboard.md            # Dashboard
├── scripts/                    # OMDb → TMDB migration, Letterboxd import
├── update.sh                   # Updater (see "Updating")
├── CHANGELOG.md
├── LICENSE
└── README.md
```

---

## Example Vault

Want to see what a filled vault looks like? Check out the [example vault](https://github.com/resMagi/obsidian-media-vault) built on this starter.

---

## Roadmap

- [ ] Games on the dashboard (templates and import already work)
- [ ] Manga / comics support
- [ ] Seasons on the dashboard

---

## License

MIT — do whatever you want with it.
