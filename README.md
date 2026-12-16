# clean-bookmarks

Small utilities for turning a browser bookmarks export into a searchable bookmark picker.

## Files

- `html2bookmarks.py` — converts a Netscape/Chrome `bookmarks.html` export into a flat `bookmarks.tsv`.
- `rofi-bookmarks.sh` — opens a bookmark picker (rofi/fzf/dmenu) and launches the selected URL.

## Usage

Convert an exported bookmarks file:

```bash
./html2bookmarks.py bookmarks.html bookmarks.tsv
```

Pick and open a bookmark:

```bash
./rofi-bookmarks.sh
```

## Notes

- The TSV format is one bookmark per line: `Folder / Title<TAB>URL`.
- `bookmarks.html` and `bookmarks.tsv` are treated as local/generated files and ignored by git.
- `rofi-bookmarks.sh` uses `BOOKMARKS_FILE` and `BOOKMARKS_ROFI_THEME` for optional overrides.
