# yths.de

Static research-log site. `build.py` renders `content/*.md` through
`templates/` into `docs/`. `docs/` is git-ignored build output: CI builds
and deploys the site to GitHub Pages on every push to `main`.

## Commands

- `pip install -r requirements-dev.txt` — runtime + test dependencies
- `python build.py` — build a local preview into `docs/`
- `pytest` — tests (`tests/test_build.py`)
- `ruff check .` — lint

The footer on every page (modification date, size history, byte count)
is the build's only state. The deploy job fetches the live landing page
to read it, so never commit `docs/`.

## Design system

@design_system/CLAUDE.md

The pages it refers to live in `design_system/site/`. The only copy of
the CSS is `assets/{reset,default,site}.css`: the site ships it and the
design-system pages link to it.

Authoring rules are documented once, in `content/help.md`.
