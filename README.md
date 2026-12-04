# News Image: 3 December 2026

A 1024x1024 newspaper-poster image summarising the world news of Thursday
3 December 2026. The finished poster is `entry.png`; the shipped `main.py`
copies it to the grader's output directory.

## Files

- `main.py` - standard-library-only entry point run by the grader.
- `render.py` - build-time PIL renderer; reads `news.json`, writes `entry.png`.
- `news.json` - all edition text and story order.
- `entry.png` - the rendered poster shipped with the entry.
- `.makefun/owner.json` - competition owner record.
- `LICENSE` - project license.

## Grader

The grader runs `python3 main.py` with Python 3.13 and no network. It copies
`entry.png` to `$MAKEFUN_OUTPUT_DIR/entry.png` (or `/output/entry.png` when the
variable is unset), then checks the copy's size, format, and dimensions.

## New edition

Edit `news.json`, run `python3 render.py`, and commit the regenerated
`entry.png` with the updated data. An optional output path can be passed as
`python3 render.py path/to/entry.png`.
