# yths.de

A static research-log site built from markdown.

## Build

```
pip install -r requirements.txt
python build.py
```

`build.py` reads markdown sources from `content/`, fills the template of
each file's type and the shared `templates/base.template` around it,
copies static assets from
`assets/` into `docs/`, and writes the rendered pages. The three CSS
sources (`reset.css`, `default.css`, `site.css`) are concatenated and
minified into a single `docs/style.css` at build time. `docs/` is a
local preview and is not committed: pushing to `main` makes CI build the
site and deploy it to GitHub Pages.

## Layout

```
content/     authored markdown — index.md, about.md, posts/*.md, projects/*.md, topics/*.md
templates/   base.template (page skeleton) + one content template per type, with {{var}} placeholders
assets/      static sources: reset.css, default.css, site.css (merged to style.css), favicon.ico, CNAME
examples/    kitchen-sink reference markdown showing every frontmatter + markdown feature per type
docs/        build output (git-ignored); CI builds and deploys it
tests/       pytest suite for build.py
design_system/  design reference pages (principles, tokens, widgets); they load the CSS in assets/
```

## Authoring

Type, slug and date come from where a file sits under `content/`;
everything else is YAML frontmatter, of which only `title` (and `summary`
on posts and projects) is required. The full reference — content types,
filename conventions, every frontmatter key, tags, markdown features — is
[content/help.md](content/help.md), published at `/help/`. Commented
starting points for each type are in [examples/](examples/).

Run `python build.py` to preview a change in `docs/`; push to `main` to
publish it. The footer's timestamp, size history and byte counter only
move when the site's content does: the deploy reads the footer of the
live landing page and carries it over if nothing else changed. The stream timeline is anchored to the newest entry's date,
so the output depends only on the sources, not on the build day.

`python build.py --debug` writes a copy with layout outlines to
`docs-debug/` (git-ignored) without touching `docs/`.

## Development

```
pip install -r requirements-dev.txt
pytest
ruff check .
```

CI (`.github/workflows/ci.yml`) runs the linter and tests on every push
and pull request. On `main` it then builds the site and deploys it to
GitHub Pages (Pages source: "GitHub Actions").
