#!/usr/bin/env bash
# Pick a bookmark and open it in the default browser.
#
# Works with rofi, fzf or dmenu (whichever is installed), and falls back to
# printing the URL if no graphical opener is available.
#
# Usage:
#   ./rofi-bookmarks
#   BOOKMARKS_FILE=/path/to/bookmarks.tsv ./rofi-bookmarks
#   BOOKMARKS_ROFI_THEME=/path/to/theme.rasi ./rofi-bookmarks
#
# The data file is plain TSV: "Folder / Title<TAB>URL", one per line.

set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
file=${BOOKMARKS_FILE:-$here/bookmarks.tsv}

# Rofi theme used by the bookmark picker. If the file is missing, rofi simply
# falls back to its own default theme.
theme=${BOOKMARKS_ROFI_THEME:-/home/henrique/Documents/2025-2026/Pessoais/config-files/rofi-config/scripts/theme.rasi}
MENU_STYLE='window { width: 700px; }
            listview {lines: 10;}'

if [[ ! -r $file ]]; then
    printf 'bookmarks file not readable: %s\n' "$file" >&2
    exit 1
fi

if command -v rofi >/dev/null 2>&1; then
    rofi_args=(-dmenu -i -p "Bookmarks")
    [[ -r $theme ]] && rofi_args+=(-theme "$theme" -theme-str "$MENU_STYLE")
    choice=$(cut -f1 "$file" | rofi "${rofi_args[@]}") || exit 0
elif command -v fzf >/dev/null 2>&1; then
    choice=$(cut -f1 "$file" | fzf --prompt="Bookmarks > ") || exit 0
elif command -v dmenu >/dev/null 2>&1; then
    choice=$(cut -f1 "$file" | dmenu -i -p "Bookmarks") || exit 0
else
    printf 'no menu program found (tried rofi, fzf, dmenu)\n' >&2
    exit 1
fi

[[ -n ${choice:-} ]] || exit 0

url=$(awk -F'\t' -v title="$choice" '$1 == title { print $2; exit }' "$file")
if [[ -z ${url:-} ]]; then
    printf 'bookmark not found: %s\n' "$choice" >&2
    exit 1
fi

if command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$url" >/dev/null 2>&1 &
elif command -v open >/dev/null 2>&1; then
    open "$url" >/dev/null 2>&1 &
else
    printf '%s\n' "$url"
fi
