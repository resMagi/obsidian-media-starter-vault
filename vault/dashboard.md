---
cssclasses:
  - full-width
  - media-dashboard
---

```dataviewjs
await dv.view("_scripts/update-check")
```

- [[#📋 Watchlist|📋 Watchlist]]
- [[#⭐ Top Rated|⭐ Top Rated]]

```dataviewjs
await dv.view("_scripts/media-dashboard", { section: "stats" })
```

## 📋 Watchlist

```dataviewjs
await dv.view("_scripts/media-dashboard", { section: "watchlist" })
```

## ⭐ Top Rated

```dataviewjs
await dv.view("_scripts/media-dashboard", { section: "top-rated" })
```
