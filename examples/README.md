# content kitchen sinks

Reference markdown files exercising every feature `build.py` supports per content type. **Not** wired into the build — they live outside `content/` so they don't publish, and they all carry `draft: true` so they would be excluded even if moved.

To use one as a starting point, copy it into the appropriate location and strip the comments and `draft: true`:

| file | copies to | notes |
| --- | --- | --- |
| `landing.md` | `content/index.md` | Only one landing per build. The body is discarded. |
| `page.md` | `content/<slug>.md` | Section-split on `##`. Set `nav_label: about` to surface in the nav. |
| `post-note.md` | `content/posts/<YYYY-MM-DD>-<slug>.md` | Long-form note. Default kind. |
| `post-thought.md` | `content/posts/<YYYY-MM-DD>-<slug>.md` | Summary-only — used as the entry label in stream and archive. |
| `post-reading.md` | `content/posts/<YYYY-MM-DD>-<slug>.md` | `read_minutes` feeds the landing's reading sparkline. |
| `project.md` | `content/projects/<YYYY-MM-DD>-<slug>.md` | `status: ongoing` / `archived`; tags drive Related. |
| `topic.md` | `content/topics/<slug>.md` | Slug must match the tag string; slug determines topic color. |

## Content types

| `type:`   | route                  | special render                                          |
| --------- | ---------------------- | ------------------------------------------------------- |
| `landing` | `/`                    | body discarded → stream timeline                        |
| `page`    | `/<slug>/`             | `##` → grid h2 sections                                 |
| `post`    | `/posts/<slug>/`       | ctx strip + prev/next; `kind:` ∈ `note`/`thought`/`reading` |
| `project` | `/projects/<slug>/`    | status badge + ctx strip + prev/next + Updates + Related |
| `topic`   | `/topics/<slug>/`      | monthly bars + co-occurrence + topic-color theming      |
| `archive` | `/archive/`            | synthesized — no markdown source                        |

### Versioning (projects and posts)

Projects and posts can optionally live in a subdirectory, with one file per snapshot:

```
content/projects/foo/2026-04-13.md       ← first snapshot
content/projects/foo/2026-05-19-1430.md  ← later snapshot, also served at /projects/foo/
```

Filenames inside a snapshot dir are `YYYY-MM-DD.md` or `YYYY-MM-DD-HHMM.md` (the optional HHMM adds time-of-day). Each snapshot becomes its own URL (`/projects/foo/<date>/`), its own stream-timeline entry, and the newest is mirrored at the slug-root `/projects/foo/`. Older snapshots show a banner pointing to the latest. Posts can also reference a project via `project: <slug>` (+ optional `project_status:` to flip the project's effective status from that date forward) — the post appears in the project's Updates section. See `examples/project.md` and `examples/post-note.md`.

## Markdown features

All `python-markdown` extensions enabled by `render_markdown` (build.py:253-258):

- `extra` — tables, fenced code, attr lists, definition lists, abbreviations, footnotes, more
- `smarty` — en-dash, em-dash, smart quotes, ellipses
- `footnotes` — `[^id]` + `[^id]: …`
- `sane_lists` — list-starts respect their number; no surprises
- `toc` — auto `id="…"` on H2-H4, depth 2-4, no permalink

Inline-HTML idioms used across the design system (markdown can't produce these — use raw HTML):

- `<p class="lede">…</p>` — lede paragraph
- `<figure class="fig">…</figure>` with `<svg>`, `<div class="lbl">`, `<p class="cap">`
- `<blockquote class="q"><p>…</p><footer><cite>…</cite></footer></blockquote>`
- `<dl class="contact">` with `<a class="urgent">` for emphasis (page-only)

## Filename date

Posts and projects encode their publication date in the filename — there is no `date:` frontmatter key. Format:

| layout | filename | example |
| --- | --- | --- |
| flat post | `content/posts/YYYY-MM-DD[-HHMM]-<slug>.md` | `content/posts/2026-05-19-2203-truncated-y-axes.md` |
| flat project | `content/projects/YYYY-MM-DD[-HHMM]-<slug>.md` | `content/projects/2026-03-01-foo.md` |
| snapshot | `content/<posts\|projects>/<slug>/YYYY-MM-DD[-HHMM].md` | `content/projects/foo/2026-05-19-1430.md` |

The optional 4-digit `HHMM` block adds time-of-day precision. When present, times render as `DD Mon YYYY · HH:MM` in stream, post header, and archive; without it, dates render as `DD Mon YYYY`.

## Auto-derived (do NOT set in frontmatter)

| field | derived from |
| --- | --- |
| `type` | location: `content/index.md` → landing; `content/topics/*` → topic; `content/posts/*` → post; `content/projects/*` → project; other `content/*.md` → page |
| `slug` | filename stem (or filename's slug-tail for posts/projects; parent dir for versioned snapshots) |
| `date` | filename prefix on posts/projects: `YYYY-MM-DD[-HHMM]` (see "Filename date" above) |
| `canonical` | `SITE_BASE_URL + url_path` |
| `og_type` | `article` for post/project, `website` elsewhere |
| `kind` | post default → `note`; project default → `project`; non-oldest snapshot → `update` |

## Frontmatter cheatsheet

| key | required for | notes |
| --- | --- | --- |
| `title` | all | shown in `<title>`, og:title; html-escaped in headings |
| `summary` | post, project | also `<meta description>` + og:description; thoughts use it as the entry label. Optional on other types. |
| `kind` | optional | override the auto default. Posts: `note` \| `thought` \| `reading`. Projects: `project` \| `update`. |
| `tags` | optional | list of strings; matched against topic slugs for coloring/linking |
| `status` | project | `ongoing` (default-ish) \| `archived` |
| `read_minutes` | optional | int; for `kind: reading` feeds the landing sparkline |
| `nav_label` | page | exactly `"about"` to surface in the main nav (also serves as the nav label) |
| `h2_slug`, `h2_label` | page | override the default section heading above pre-`##` content |
| `og_type` | optional | override the auto default (e.g. `profile` on the about page) |
| `canonical` | optional | override the auto-derived canonical URL |
| `project`, `project_status` | post (optional) | link the post to a project's Updates section |
| `draft` | optional | truthy → doc excluded from the build |
