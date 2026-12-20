// media-note.js — renders the header of a Media DB note (poster, title,
// status, details, external links). Called from the note templates:
//
//   ```dataviewjs
//   await dv.view("_scripts/media-note")
//   ```
//
// Managed by the starter vault: updates replace this file. Put your own
// extensions into _scripts/custom/ (see README → "Customizing").

const p = dv.current()
if (!p) return

const has = v => v !== undefined && v !== null && v !== "" && v !== "unknown" && v !== "N/A"
const list = v => (Array.isArray(v) ? v : has(v) ? [v] : []).filter(has)
const join = v => list(v).join(", ")
const minutes = v => (has(v) && /^\d+$/.test(String(v)) ? `${v} min` : v)
const count = v => (Number(v) > 0 ? v : null)
// Dates written by the old "MM-DD-YYYYY" setting look like 04-20-02007.
const date = v => {
  if (!has(v)) return null
  const m = String(v).match(/^(\d{2})-(\d{2})-0?(\d{4})$/)
  return m ? `${m[3]}-${m[1]}-${m[2]}` : String(v).replace(/T.*$/, "")
}

const root = dv.container.createEl("div", { cls: "media-note" })

// ── Poster + title ────────────────────────────────────────────────
if (has(p.image)) {
  root.createEl("img", { cls: "media-note-poster", attr: { src: p.image, alt: p.title ?? "", loading: "lazy" } })
}
const head = root.createEl("div", { cls: "media-note-head" })
const displayTitle = p.englishTitle && p.englishTitle !== p.title ? p.englishTitle : p.title
head.createEl("h1", { cls: "media-note-title", text: displayTitle ?? p.file.name })
if (displayTitle !== p.title && has(p.title)) head.createEl("div", { cls: "media-note-subtitle", text: p.title })

// ── Status line ───────────────────────────────────────────────────
const status = []
if (p.released === false) status.push("Not released yet")
else if (p.airing === true) status.push("Still airing")
const done = p.watched === true || p.read === true || p.played === true || Number(p.personalRating) > 0
if (done) {
  const verb = p.type === "book" ? "Read" : p.type === "game" ? "Played" : "Watched"
  const when = p.lastWatched || p.lastRead
  status.push(has(when) ? `${verb} · ${when}` : verb)
}
if (Number(p.personalRating) > 0) status.push(`⭐ ${p.personalRating}`)
if (status.length) head.createEl("div", { cls: "media-note-status", text: status.join("  ·  ") })

// ── Details ───────────────────────────────────────────────────────
const rows = {
  movie: [
    ["Genres", join(p.genres)],
    ["Online rating", has(p.onlineRating) && p.onlineRating !== 0 ? `★ ${p.onlineRating}` : null],
    ["Duration", minutes(p.duration)],
    ["Premiere", date(p.premiere)],
    ["Director", join(p.director)],
    ["Writer", join(p.writer)],
    ["Cast", join(p.actors)],
    ["Studio", join(p.studio)],
  ],
  series: [
    ["Genres", join(p.genres)],
    ["Online rating", has(p.onlineRating) && p.onlineRating !== 0 ? `★ ${p.onlineRating}` : null],
    ["Episodes", count(p.episodes)],
    ["Episode length", minutes(p.duration)],
    ["Aired", [date(p.airedFrom), p.airing ? "today" : date(p.airedTo)].filter(has).join(" – ")],
    ["Created by", join(p.writer)],
    ["Cast", join(p.actors)],
    ["Studio", join(p.studio)],
  ],
  season: [
    ["Season", has(p.seasonNumber) ? `${p.seasonNumber}${has(p.seasonTitle) ? ` · ${p.seasonTitle}` : ""}` : null],
    ["Episodes", count(p.episodes)],
    ["Aired", [date(p.airedFrom), date(p.airedTo)].filter(has).join(" – ")],
    ["Online rating", has(p.onlineRating) && p.onlineRating !== 0 ? `★ ${p.onlineRating}` : null],
  ],
  book: [
    ["Author", join(p.author)],
    ["Year", p.year],
    ["Pages", count(p.pages)],
    ["Online rating", has(p.onlineRating) && p.onlineRating !== 0 ? `★ ${p.onlineRating}` : null],
    ["ISBN", p.isbn13 ?? p.isbn],
  ],
  game: [
    ["Genres", join(p.genres)],
    ["Released", date(p.releaseDate) ?? p.year],
    ["Developer", join(p.developers)],
    ["Publisher", join(p.publishers)],
    ["Online rating", has(p.onlineRating) && p.onlineRating !== 0 ? `★ ${p.onlineRating}` : null],
  ],
}[p.type] ?? []

const details = root.createEl("div", { cls: "media-note-details" })
for (const [label, value] of rows) {
  if (!has(value)) continue
  details.createEl("div", { cls: "media-note-label", text: label })
  details.createEl("div", { cls: "media-note-value", text: String(value) })
}

if (has(p.plot)) root.createEl("p", { cls: "media-note-plot", text: p.plot })

// ── External links ────────────────────────────────────────────────
const src = String(p.dataSource ?? "")
const id = String(p.id ?? "")
const imdbId = has(p.imdbId) ? String(p.imdbId) : id.startsWith("tt") ? id : null
const tmdbId = has(p.tmdbId) ? String(p.tmdbId) : src.startsWith("TMDB") && p.type !== "season" ? id : null
const q = encodeURIComponent([p.englishTitle ?? p.title, p.year].filter(has).join(" "))

const links = []
if (src.startsWith("TMDB") && has(p.url)) links.push(["TMDB", p.url])
else if (tmdbId) links.push(["TMDB", `https://www.themoviedb.org/${p.type === "series" ? "tv" : "movie"}/${tmdbId}`])
if (imdbId) links.push(["IMDb", `https://www.imdb.com/title/${imdbId}/`])
if (p.type === "movie") {
  if (tmdbId) links.push(["Letterboxd", `https://letterboxd.com/tmdb/${tmdbId}/`])
  else if (imdbId) links.push(["Letterboxd", `https://letterboxd.com/imdb/${imdbId}/`])
  else links.push(["Letterboxd", `https://letterboxd.com/search/${q}/`])
}
if (p.type === "book") {
  if (has(p.url)) links.push(["Open Library", p.url])
  links.push(["Goodreads", `https://www.goodreads.com/search?q=${encodeURIComponent(has(p.isbn13) ? p.isbn13 : decodeURIComponent(q))}`])
}
if (p.type === "game" && has(p.url)) links.push([src.replace(/API$/, "") || "Source", p.url])
if (["movie", "series", "season"].includes(p.type) && !links.length && has(p.url)) links.push(["Source", p.url])

// Extension point: _scripts/custom/note-links.js may add links. It receives
// { page, links } and can push [label, url] pairs onto `links`.
const customFile = "_scripts/custom/note-links.js"
if (await app.vault.adapter.exists(customFile)) {
  try {
    await dv.view(customFile.replace(/\.js$/, ""), { page: p, links })
  } catch (e) {
    console.error("media-note: custom links failed", e)
  }
}

if (links.length) {
  const bar = root.createEl("div", { cls: "media-note-links" })
  for (const [label, href] of links) {
    bar.createEl("a", { cls: "media-note-link external-link", text: label, attr: { href, target: "_blank", rel: "noopener" } })
  }
}
