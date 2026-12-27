# yths.de

A static research-log site built from markdown.

## Build

```
pip install -r requirements.txt
python build.py
```

`build.py` reads markdown sources from `content/`, picks a template from
`templates/` per `type:` frontmatter, copies static assets from
`assets/` into `docs/`, and writes the rendered pages. The three CSS
sources (`reset.css`, `default.css`, `site.css`) are concatenated and
minified into a single `docs/style.css` at build time. `docs/` is the
publication root served by GitHub Pages.

## Layout

```
content/     authored markdown — index.md, about.md, posts/*.md, projects/*.md, topics/*.md
templates/   page templates (one per content type) with {{var}} placeholders
assets/      static sources: reset.css, default.css, site.css (merged to style.css), favicon.ico, CNAME
examples/    kitchen-sink reference markdown showing every frontmatter + markdown feature per type
docs/        build output, committed to git, served by GitHub Pages
tests/       pytest suite for build.py
design_system/  design reference (principles, tokens, widgets) the site's CSS derives from
```

## Authoring

Every markdown file has YAML frontmatter. The only required key is
`title`. Posts and projects also require `summary`. Everything else is
optional and only set to override a default:

| key | when to set |
| --- | --- |
| `summary` | required on posts/projects; optional elsewhere (drives `<meta description>` + og:description) |
| `kind` | post: `note` (default) / `thought` / `reading`; project: `project` (default) / `update` (default on non-oldest snapshots) |
| `tags` | free-form list of strings |
| `status` | projects only: `ongoing` (default) / `archived` |
| `read_minutes` | int — appears in stream + post header; for `kind: reading` it also feeds the landing's reading sparkline |
| `nav_label: about` | pages only — gate that adds the page to the main nav |
| `h2_label`, `h2_slug` | pages only — override the default section heading above pre-`##` content |
| `og_type` | override the Open Graph type (default: `article` for post/project, `website` elsewhere) |
| `canonical` | override the auto-derived canonical URL |
| `project`, `project_status` | posts only — link a post to a project's Updates section |
| `draft` | truthy → doc excluded from the build |

Type, slug, and date are **derived from the file's location**, not
frontmatter:

| file layout | `type` | `slug` | `date` |
| --- | --- | --- | --- |
| `content/index.md` | `landing` | — | — |
| `content/<slug>.md` | `page` | filename stem | — |
| `content/topics/<slug>.md` | `topic` | filename stem | — |
| `content/posts/<YYYY-MM-DD[-HHMM]>-<slug>.md` | `post` | trailing slug | filename prefix |
| `content/projects/<YYYY-MM-DD[-HHMM]>-<slug>.md` | `project` | trailing slug | filename prefix |
| `content/<posts\|projects>/<slug>/<YYYY-MM-DD[-HHMM]>.md` | `post`/`project` | parent dir | filename |

The optional 4-digit HHMM block adds time-of-day precision (renders as
"DD Mon YYYY · HH:MM"). Topic slugs must match the tag string used in
posts/projects (the topic page is found by tag lookup).

Rerun `python build.py` after every content change and commit `docs/`
with it. A build that would leave `docs/` unchanged writes nothing; the
footer's timestamp, size history and byte counter only move when the
site does. The stream timeline is anchored to the newest entry's date,
so the output depends only on the sources, not on the build day.

## Development

```
pip install -r requirements-dev.txt
pytest
ruff check .
```

CI (`.github/workflows/ci.yml`) runs the linter and tests and fails if
`docs/` is not up to date with the sources.
