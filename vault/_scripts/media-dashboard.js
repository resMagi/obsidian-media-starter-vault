// media-dashboard.js — dashboard sections, used by dashboard.md:
//
//   ```dataviewjs
//   await dv.view("_scripts/media-dashboard", { section: "watchlist" })
//   ```
//
// input.section: "stats" | "watchlist" | "top-rated"
// input.pageSize: cards shown before "Show all" (default 5)
// input.folders:  override folders, e.g. { movies: "Media DB/movies" }
//
// Managed by the starter vault: updates replace this file.

const section = input?.section ?? "watchlist"
const pageSize = input?.pageSize ?? 5
const folders = Object.assign(
  { movies: "Media DB/movies", series: "Media DB/series", books: "Media DB/books" },
  input?.folders ?? {}
)

// A title counts as done once it is marked watched/read OR has a personal
// rating. The Bases in lists/ use the same rule.
const isDone = p => p.watched === true || p.read === true || p.played === true || Number(p.personalRating) > 0
const isOpen = p => !isDone(p)

const columns = [
  { emoji: "🎬", label: "Movies", verb: "watched", pages: dv.pages(`"${folders.movies}"`).where(p => p.type === "movie") },
  { emoji: "📺", label: "Series", verb: "watched", pages: dv.pages(`"${folders.series}"`).where(p => p.type === "series") },
  { emoji: "📚", label: "Books", verb: "read", pages: dv.pages(`"${folders.books}"`).where(p => p.type === "book") },
]

const wrapper = dv.container.createEl("div", { cls: "media-wrapper" })

const titleOf = p => p.englishTitle ?? p.title ?? p.file.name
const genresOf = p => {
  const g = p.genres ?? p.genre ?? []
  return (Array.isArray(g) ? g : [g]).filter(x => typeof x === "string" && x.trim()).map(x => x.trim())
}

function renderCard(container, p, emoji, ratingProp, ratingIcon) {
  const card = container.createEl("div", { cls: "media-card-row" })
  card.addEventListener("click", ev => {
    app.workspace.openLinkText(p.file.path, dv.current()?.file?.path ?? "", ev.ctrlKey || ev.metaKey)
  })
  if (p.image && p.image !== "N/A") {
    card.createEl("img", { cls: "media-card-row-img", attr: { src: p.image, alt: titleOf(p), loading: "lazy" } })
  } else {
    card.createEl("div", { cls: "media-card-row-img media-card-row-img--placeholder", text: emoji })
  }
  const info = card.createEl("div", { cls: "media-card-row-info" })
  info.createEl("div", { cls: "media-card-row-title", text: titleOf(p) })
  const rating = Number(p[ratingProp])
  info.createEl("div", {
    cls: "media-card-row-meta",
    text: [p.year, rating > 0 ? `${ratingIcon} ${p[ratingProp]}` : null].filter(Boolean).join(" · "),
  })
}

function renderList(col, sorted, emoji, ratingProp, ratingIcon) {
  const listEl = col.createEl("div", { cls: "media-col-list" })
  const btn = col.createEl("button", { cls: "media-load-more", text: "Show all" })
  let expanded = false
  const draw = () => {
    listEl.empty()
    if (!sorted.length) {
      listEl.createEl("div", { cls: "media-col-empty", text: "Nothing here yet." })
    }
    for (const p of expanded ? sorted : sorted.slice(0, pageSize)) renderCard(listEl, p, emoji, ratingProp, ratingIcon)
    btn.textContent = expanded ? "Show less" : `Show all (${sorted.length})`
    btn.style.display = sorted.length > pageSize ? "block" : "none"
  }
  btn.addEventListener("click", () => { expanded = !expanded; draw() })
  draw()
  return draw
}

function header(col, c, countText) {
  const h = col.createEl("div", { cls: "media-col-header" })
  h.createEl("span", { text: c.emoji })
  h.createEl("span", { text: c.label })
  h.createEl("span", { cls: "media-col-count", text: countText })
}

const grid = () => wrapper.createEl("div", { cls: "media-main-grid" })

if (section === "stats") {
  const statsEl = wrapper.createEl("div", { cls: "media-stats-wrap" })
  for (const c of columns) {
    const done = c.pages.where(isDone).length
    const pill = statsEl.createEl("div", { cls: "media-stat-pill" })
    pill.createEl("span", { text: c.emoji })
    pill.createEl("strong", { text: String(done) })
    pill.createEl("span", { text: `${c.verb} ·` })
    pill.createEl("strong", { text: String(c.pages.length - done) })
    pill.createEl("span", { text: `to go · ${c.label}` })
  }
}

if (section === "watchlist") {
  const g = grid()
  for (const c of columns) {
    const col = g.createEl("div", { cls: "media-col" })
    const open = c.pages.where(isOpen)
    header(col, c, `${c.pages.length - open.length} / ${c.pages.length}`)

    const select = col.createEl("div", { cls: "media-col-select-wrap" }).createEl("select", { cls: "media-col-select" })
    select.createEl("option", { value: "", text: "All genres" })
    for (const genre of [...new Set(open.array().flatMap(genresOf))].sort()) select.createEl("option", { value: genre, text: genre })

    const sortedFor = genre => open
      .where(p => !genre || genresOf(p).some(x => x.toLowerCase() === genre.toLowerCase()))
      .sort(p => Number(p.onlineRating) || 0, "desc")
      .array()

    let sorted = sortedFor("")
    const listHost = col.createEl("div")
    const redraw = () => { listHost.empty(); renderList(listHost, sorted, c.emoji, "onlineRating", "★") }
    select.addEventListener("change", () => { sorted = sortedFor(select.value); redraw() })
    redraw()
  }
}

if (section === "top-rated") {
  const g = grid()
  for (const c of columns) {
    const sorted = c.pages.where(p => Number(p.personalRating) > 0).sort(p => Number(p.personalRating), "desc").array()
    if (!sorted.length) continue
    const col = g.createEl("div", { cls: "media-col" })
    header(col, c, `${sorted.length} rated`)
    renderList(col, sorted, c.emoji, "personalRating", "⭐")
  }
}
