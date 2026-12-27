# yths.de

Static research-log site. `build.py` renders `content/*.md` through
`templates/` into `docs/`, the committed publication root served by
GitHub Pages.

## Commands

- `pip install -r requirements-dev.txt` — runtime + test dependencies
- `python build.py` — build; writes nothing when the output is unchanged
- `pytest` — tests (`tests/test_build.py`)
- `ruff check .` — lint

After changing `content/`, `templates/`, `assets/` or `build.py`, rebuild
and commit `docs/` together with the sources; CI fails if they differ.

## Design system

@design_system/CLAUDE.md

The files it refers to live in `design_system/site/`. The CSS the site
actually ships is `assets/{reset,default,site}.css`.
