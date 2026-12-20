#!/usr/bin/env bash
# update.sh — update a vault built from obsidian-media-starter-vault to the
# latest (or a given) release.
#
#   curl -fsSL https://raw.githubusercontent.com/resMagi/obsidian-media-starter-vault/main/update.sh | bash -s -- /path/to/vault
#
# Options:
#   --version vX.Y.Z    install this release instead of the latest
#   --overwrite-seeds   also replace seed files (dashboard, templates, lists,
#                       plugin settings) with the release versions
#   --dry-run           only show what would change
#
# Only the files listed in the release's _scripts/starter-manifest.txt are
# touched. Replaced files are backed up to <vault>/.starter-backup/<timestamp>/.
# Close Obsidian (or at least the vault) before running it.

set -euo pipefail

REPO="${MEDIA_STARTER_REPO:-resMagi/obsidian-media-starter-vault}"
VERSION=""
OVERWRITE_SEEDS=0
DRY_RUN=0
VAULT=""

usage() {
  cat <<'EOF'
Usage: update.sh [--version vX.Y.Z] [--overwrite-seeds] [--dry-run] [VAULT_DIR]

Updates the starter files (scripts, plugins, CSS) of a media vault to a
release of obsidian-media-starter-vault. Your notes are never touched;
dashboard, templates, lists and plugin settings are only added if missing
(use --overwrite-seeds to replace them too). Backups go to
VAULT_DIR/.starter-backup/.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --version) VERSION="${2:?--version needs a value}"; shift 2 ;;
    --overwrite-seeds) OVERWRITE_SEEDS=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "Unknown option: $1" >&2; exit 2 ;;
    *) VAULT="$1"; shift ;;
  esac
done

# ── Locate the vault ─────────────────────────────────────────────────────
if [ -z "$VAULT" ]; then
  if [ -d "./vault/.obsidian" ]; then VAULT="./vault"; else VAULT="."; fi
fi
if [ ! -d "$VAULT/.obsidian" ]; then
  echo "error: '$VAULT' is not an Obsidian vault (no .obsidian folder)." >&2
  echo "Pass the vault folder: update.sh /path/to/vault" >&2
  exit 1
fi
VAULT="$(cd "$VAULT" && pwd)"

need() { command -v "$1" >/dev/null 2>&1 || { echo "error: '$1' is required." >&2; exit 1; }; }
need curl; need tar

current_version() {
  local f="$1/_scripts/starter-manifest.txt"
  [ -f "$f" ] && sed -n 's/^version[[:space:]]\{1,\}//p' "$f" | head -n1 || true
}
CURRENT="$(current_version "$VAULT")"

# ── Resolve the release ──────────────────────────────────────────────────
# MEDIA_STARTER_TARBALL=<file.tar.gz> installs from a local archive (testing).
if [ -n "${MEDIA_STARTER_TARBALL:-}" ]; then VERSION="${VERSION:-local}"; fi
if [ -z "$VERSION" ]; then
  VERSION="$(curl -fsSL "https://api.github.com/repos/$REPO/releases/latest" \
    | sed -n 's/^[[:space:]]*"tag_name":[[:space:]]*"\([^"]*\)".*/\1/p' | head -n1)"
  [ -n "$VERSION" ] || { echo "error: could not determine the latest release of $REPO." >&2; exit 1; }
fi

echo "Vault:     $VAULT"
echo "Installed: ${CURRENT:-unknown (pre-1.1.0)}"
echo "Release:   $VERSION"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
if [ -n "${MEDIA_STARTER_TARBALL:-}" ]; then
  cp "$MEDIA_STARTER_TARBALL" "$TMP/release.tar.gz"
else
  curl -fsSL "https://github.com/$REPO/archive/refs/tags/$VERSION.tar.gz" -o "$TMP/release.tar.gz"
fi
tar -xzf "$TMP/release.tar.gz" -C "$TMP"
SRC="$(find "$TMP" -mindepth 2 -maxdepth 2 -type d -name vault | head -n1)"
MANIFEST="$SRC/_scripts/starter-manifest.txt"
[ -f "$MANIFEST" ] || { echo "error: release $VERSION has no update manifest." >&2; exit 1; }

# The release you have installed, to tell untouched seed files (safe to
# update) from ones you customized. Vaults without a manifest are v1.0.0.
BASE=""
BASE_TAG="v${CURRENT:-1.0.0}"; BASE_TAG="v${BASE_TAG#v}"
mkdir -p "$TMP/base"
if [ -n "${MEDIA_STARTER_BASE_TARBALL:-}" ]; then
  cp "$MEDIA_STARTER_BASE_TARBALL" "$TMP/base.tar.gz"
else
  curl -fsSL "https://github.com/$REPO/archive/refs/tags/$BASE_TAG.tar.gz" -o "$TMP/base.tar.gz" 2>/dev/null || true
fi
if [ -s "$TMP/base.tar.gz" ] && tar -xzf "$TMP/base.tar.gz" -C "$TMP/base" 2>/dev/null; then
  BASE="$(find "$TMP/base" -mindepth 2 -maxdepth 2 -type d -name vault | head -n1)"
fi

# ── Apply ────────────────────────────────────────────────────────────────
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$VAULT/.starter-backup/$STAMP"
changed=0; added=0; kept=()

backup() {
  local rel="$1"
  [ -f "$VAULT/$rel" ] || return 0
  mkdir -p "$BACKUP/$(dirname "$rel")"
  cp -p "$VAULT/$rel" "$BACKUP/$rel"
}

install_file() {
  local rel="$1" label="$2"
  if [ "$DRY_RUN" -eq 1 ]; then echo "  $label  $rel"; return; fi
  backup "$rel"
  mkdir -p "$VAULT/$(dirname "$rel")"
  cp "$SRC/$rel" "$VAULT/$rel"
  echo "  $label  $rel"
}

while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in ''|'#'*) continue ;; esac
  kind="${line%% *}"; rel="${line#* }"
  case "$kind" in managed|seed) ;; *) continue ;; esac
  if [ ! -f "$SRC/$rel" ]; then echo "  warn: $rel listed but missing in release" >&2; continue; fi

  if [ ! -f "$VAULT/$rel" ]; then
    install_file "$rel" "add    "; added=$((added + 1))
  elif cmp -s "$SRC/$rel" "$VAULT/$rel"; then
    :
  elif [ "$kind" = managed ] || [ "$OVERWRITE_SEEDS" -eq 1 ]; then
    install_file "$rel" "update "; changed=$((changed + 1))
  elif [ -n "$BASE" ] && [ -f "$BASE/$rel" ] && cmp -s "$BASE/$rel" "$VAULT/$rel"; then
    install_file "$rel" "update "; changed=$((changed + 1))   # unchanged since $BASE_TAG
  else
    kept+=("$rel")
  fi
done < "$MANIFEST"

echo
if [ "$DRY_RUN" -eq 1 ]; then
  echo "Dry run: nothing was written."
else
  echo "Done: $added added, $changed updated."
  if [ "$changed" -gt 0 ] && [ -d "$BACKUP" ]; then echo "Backups of replaced files: $BACKUP"; fi
fi

if [ "${#kept[@]}" -gt 0 ]; then
  echo
  echo "You customized these files, so they were kept:"
  for k in "${kept[@]}"; do echo "  - $k"; done
  echo "Compare them with https://github.com/$REPO/tree/$VERSION/vault and copy over what you want,"
  echo "or re-run with --overwrite-seeds to replace them (backups are kept)."
fi

echo
echo "Release notes: https://github.com/$REPO/releases/tag/$VERSION"
echo "Restart Obsidian (or reload the vault) to load updated plugins."
