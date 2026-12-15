# Review Helper — Modern Desktop Edition

An additive desktop interface for the existing Review Helper project. The original
`TableAnimeFormatting.py` CLI and the existing `Anime.txt` / `listexample.txt` files are kept intact.

## Run

Requires Python 3.10 or newer. The new interface uses only the Python standard
library; Tkinter is included with most Windows Python installations.

**Windows:** double-click `run.bat` or run:

```powershell
py app.py
```

**macOS / Linux:**

```bash
python3 app.py
```

On Linux, install the system Tk package if it is missing (for example,
`python3-tk` on Debian/Ubuntu).

## Workspaces

- **Overview** — archive totals, average scores, dropped-title count, a rating
  distribution chart, and highest-rated titles.
- **Library** — search titles and inspect each installment's score, ratings,
  arcs, music, favourite scenes, full review, and watch history. Wrapped table
  continuations are kept as line breaks so multi-paragraph reviews remain readable.
- **Review Studio** — the main guided review workflow. Paste episode scores and
  installment boundaries to see live per-installment and overall averages, then
  use **Calculate & build review table** to create editable rows. Work on reviews,
  episode tags/MVPs, music, arcs, favourite scenes, and watch history in one place.
  Draft content is kept when
  navigating to another workspace and back. Episode tags and MVP totals are
  grouped by each installment boundary; Average Review category scores trigger
  an automatic search across the whole archive while you type. Close matches
  appear beside the review editor. Export the fixed-width table or append it
  using the existing `NAME:` / `RATING:` text format.
- **Music & Files** — format YouTube, Spotify, and Fandom track lists; rename
  music files in Solo Mission or Co-op Replay mode; rename video/subtitle files.
  Every rename is previewed first. Existing destinations are never overwritten.
- **Review Tools** — standalone review-template generator. Scene formatting,
  episode-tag analysis, review matching, and watch-history calculations are
  embedded in Review Studio because they populate the review being created.

## Data compatibility

The app reads the current plain-text database format: `NAME:`, `RATING:`,
and the grid table with Installment, Score, Episodes, Ratings, Arcs, 9+ Episodes,
10/10 Episodes, Music, Favourite Scenes, Review, and History columns.

It preserves UTF-8 text and does not normalize away Japanese kanji, kana,
accents, or other Unicode. Table exports wrap the Review text at approximately
230 display columns by default, using display-width-aware wrapping for CJK
characters. The stored review text itself is not shortened.

The legacy script remains available as `TableAnimeFormatting.py`. It is
unchanged in this branch, so its existing procedural CLI workflows remain
available. The desktop app is additive and does not import or execute the CLI
at startup.

The regression suite checks the included Anime.txt archive and listexample.txt
track sample alongside synthetic Unicode/table, category-comparison, and
season-aware episode-tag fixtures.

## Safety notes

- File renaming is preview-only until you press **Apply safe renames** and confirm.
- Name collisions and pre-existing destination paths are flagged in the preview.
- The app does not delete database records.
- Appending a record writes UTF-8 text to the selected database. Keep a backup
  of your text database before making substantial changes.

## Tests

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```
