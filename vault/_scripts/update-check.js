// update-check.js — shows a banner on the dashboard when a newer release of
// the starter vault exists. Checks GitHub at most every 12 hours.
//
//   ```dataviewjs
//   await dv.view("_scripts/update-check")
//   ```
//
// Remove that block from dashboard.md to turn the check off.
// Managed by the starter vault: updates replace this file.

const MANIFEST = "_scripts/starter-manifest.txt"
const CACHE_KEY = "media-starter-update-check"
const CACHE_MS = 12 * 60 * 60 * 1000

const manifest = (await app.vault.adapter.exists(MANIFEST)) ? await app.vault.adapter.read(MANIFEST) : ""
const field = name => (manifest.match(new RegExp(`^${name}\\s+(.+)$`, "m")) ?? [])[1]?.trim()
const current = field("version")
const repo = field("repo") ?? "resMagi/obsidian-media-starter-vault"
if (!current) return

const parse = v => String(v).replace(/^v/, "").split(/[.-]/).map(n => parseInt(n, 10) || 0)
const newer = (a, b) => {
  const x = parse(a), y = parse(b)
  for (let i = 0; i < Math.max(x.length, y.length); i++) if ((x[i] ?? 0) !== (y[i] ?? 0)) return (x[i] ?? 0) > (y[i] ?? 0)
  return false
}

let latest = null
try {
  const cached = JSON.parse(localStorage.getItem(CACHE_KEY) ?? "null")
  if (cached && cached.repo === repo && Date.now() - cached.at < CACHE_MS) {
    latest = cached.release
  } else {
    const res = await fetch(`https://api.github.com/repos/${repo}/releases/latest`, { headers: { Accept: "application/vnd.github+json" } })
    if (res.ok) {
      const r = await res.json()
      latest = { tag: r.tag_name, url: r.html_url, name: r.name }
      localStorage.setItem(CACHE_KEY, JSON.stringify({ repo, at: Date.now(), release: latest }))
    }
  }
} catch (e) {
  console.debug("update-check: offline or rate limited", e)
}

if (!latest?.tag || !newer(latest.tag, current)) return

const basePath = app.vault.adapter.basePath ?? "/path/to/your/vault"
const command = `curl -fsSL https://raw.githubusercontent.com/${repo}/main/update.sh | bash -s -- "${basePath}"`

const banner = dv.container.createEl("div", { cls: "media-update-banner" })
banner.createEl("span", { cls: "media-update-text", text: `⬆️ Starter vault ${latest.tag} is available (you have v${current.replace(/^v/, "")}).` })
banner.createEl("a", { cls: "external-link", text: "Release notes", attr: { href: latest.url, target: "_blank", rel: "noopener" } })
const btn = banner.createEl("button", { cls: "media-update-btn", text: "Copy update command" })
btn.addEventListener("click", async () => {
  await navigator.clipboard.writeText(command)
  btn.textContent = "Copied — paste it into a terminal"
})
banner.createEl("div", { cls: "media-update-hint", text: "The update replaces only starter files (scripts, plugins, CSS) and keeps backups. Your notes, lists and templates stay untouched." })
