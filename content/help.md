---
title: "yths · help"
h2_label: Overview
summary: "How to author new content for the site — page types, filename conventions, frontmatter, and the few things that need a real reason to override."
---

This page describes everything an author needs to add a new entry to the site. It is intentionally not linked from the main navigation; reach it via `/help/` when you need it. Every example below corresponds to a working kitchen-sink file in `examples/` — use those as starting templates and strip the comments before publishing.

The build is `python build.py` (after `pip install -r requirements.txt`). It reads `content/`, picks a template per type, and writes `docs/`. Rerun the build after every edit; the footer's byte counter only updates from a fresh build.

## Types

The site has five authored types plus one synthesized type. The build chooses a type from the file's location — never from frontmatter.

| put a file here | type | url | rendered as |
| --- | --- | --- | --- |
| `content/index.md` | `landing` | `/` | stream timeline (body discarded) |
| `content/<slug>.md` | `page` | `/<slug>/` | section-split prose; `##` becomes a grid heading |
| `content/posts/<YYYY-MM-DD[-HHMM]>-<slug>.md` | `post` | `/posts/<slug>/` | header + prose + ctx strip + prev/next |
| `content/projects/<YYYY-MM-DD[-HHMM]>-<slug>.md` | `project` | `/projects/<slug>/` | status badge + prose + Updates + Related |
| `content/projects/<slug>/<YYYY-MM-DD[-HHMM]>.md` | `project` (versioned) | `/projects/<slug>/<date>/` + mirrored at `/projects/<slug>/` | snapshot in a per-project timeline |
| `content/topics/<slug>.md` | `topic` | `/topics/<slug>/` | monthly bars + co-occurrence + entries list |
| — | `archive` | `/archive/` | synthesized — no source file; lists every dated entry by year/month |

Posts can also be versioned by living in a subdirectory (`content/posts/<slug>/<YYYY-MM-DD[-HHMM]>.md`). Flat single-file posts are the common case.

## Filenames

Posts and projects encode their publication date in the filename, not the frontmatter:

```
content/posts/2026-05-19-truncated-y-axes.md            ← day precision
content/posts/2026-05-19-2203-truncated-y-axes.md       ← day + HHMM precision
content/projects/2026-03-01-foo.md                      ← flat project
content/projects/foo/2026-04-13.md                      ← versioned snapshot
content/projects/foo/2026-05-19-1430.md                 ← versioned snapshot with time
```

The optional 4-digit `HHMM` block adds time-of-day precision. When present, times render as `DD Mon YYYY · HH:MM` in stream, post header, and archive. When absent, dates render as `DD Mon YYYY`.

For flat posts/projects, the trailing slug is the URL slug. For versioned snapshots, the parent directory name is the slug — the filename is only the date.

Topics, pages, and the landing have no date. Their filename's stem becomes the slug (e.g. `content/topics/perception.md` → `/topics/perception/`).

Topic slugs must match the tag string used in posts/projects exactly. `content/topics/perception.md` makes the tag `perception` clickable everywhere it appears; without that file, the tag still renders but as a plain (non-link) chip.

## Required

| key | when required | notes |
| --- | --- | --- |
| `title` | every file | shown in `<title>`, og:title, and the page header |
| `summary` | posts and projects | also feeds `<meta description>` + og:description. For `kind: thought` entries the summary IS the entry text in the stream and archive. For `kind: reading`, write it as a citation line: `"Author, _Title_, Year — short note."` |

That is the entire required surface. Everything else is optional.

## Optional

| key | applies to | notes |
| --- | --- | --- |
| `kind` | post / project | post default → `note` (title + summary). Override to `thought` (italic summary, no title in stream) or `reading` (compact "Read: …" citation line). Project default → `project`; non-oldest snapshots default to `update`. |
| `tags` | post / project | list of strings. See "Tags & colors" below. |
| `status` | project | `ongoing` (default) or `archived`. Anything not `archived` gets the standard badge; `archived` gets muted styling. |
| `read_minutes` | post (optional) | integer. Shown in stream + post header. |
| `nav_label: about` | page | gate that adds the page to the main nav. Only the literal value `about` triggers inclusion; any other value is ignored. |
| `h2_label` | page | label for the default section heading above pre-`##` content. Default: `"Page"`. |
| `h2_slug` | page | anchor id for that default heading. Default: the page slug. |
| `og_type` | any | override the Open Graph type. Default: `article` for post/project, `website` elsewhere. Override only for something genuinely different (e.g. `profile` on the about page). |
| `canonical` | any | override the auto-derived canonical URL (`SITE_BASE_URL + url_path`). Usually omit. |
| `project` | post | slug of a project to attach this post to. The post stays in the global stream AND appears in that project's Updates section. |
| `project_status` | post (requires `project:`) | flip the linked project's effective status (e.g. `archived`) from this post's date forward. |
| `draft: true` | any | exclude this file from the build. |
| `summary` (on topic/landing/page) | any | optional even though it's required on posts/projects — drives `<meta description>` if you want one richer than the page title. |

## Derived

These are derived from the file's location and contents; setting them in frontmatter is a no-op at best and an error at worst.

| field | derived from |
| --- | --- |
| `type` | the file's path (see "Page types" above) |
| `slug` | filename stem (or filename's slug-tail for posts/projects; parent dir name for versioned snapshots) |
| `date` | filename prefix on posts/projects; nothing for other types |

Older docs may still reference a `description:` key — the build does not read it. Use `summary` instead.

## Tags

Tags are free-form strings on a post or project. The build does two things with them:

1. **Linkifies** any tag whose value matches a topic page's slug (`content/topics/<slug>.md`). Clicking the chip jumps to that topic's page.
2. **Colors every chip**. There are nine colour slots — three shades each of cyan, violet and magenta — ordered so the first ones are the most distinct. Topics listed in `TOPIC_ORDER` in `build.py` (`perception`, `tools`, `method`, `uncertainty`, `cartography`) take the slots in that order and keep them for good. Every other tag is hashed into one of the same slots: same tag → same colour, across pages and across builds. Each slot has a light-theme and a dark-theme shade, emitted as `light-dark()`.

To make a tag clickable, create a topic page at `content/topics/<tag>.md` whose stem equals the tag string. To give a tag a fixed, collision-free colour, append it to `TOPIC_ORDER` in `build.py` — append only, so existing topics keep their colours.

## Markdown

All `python-markdown` extensions enabled by `render_markdown`:

- `extra` — tables, fenced code, attr lists, definition lists, abbreviations, footnotes
- `smarty` — en-dashes, em-dashes, smart quotes, ellipses
- `footnotes` — `[^id]` references + `[^id]: …` definitions
- `sane_lists` — list-starts respect the number you wrote
- `toc` — auto `id="…"` on H2–H4 (depth 2–4), no permalink rendered

A handful of inline-HTML idioms are used across the design system that markdown can't produce — copy them verbatim from `examples/page.md` or `examples/post-note.md`:

- `<p class="lede">…</p>` — opening paragraph with a 2px inner-border accent
- `<figure class="fig">` with `<svg>`, `<div class="lbl">`, `<p class="cap">` — theme-aware inline-SVG figures
- `<blockquote class="q"><p>…</p><footer><cite>…</cite></footer></blockquote>` — styled pull-quotes
- `<dl class="contact">` with optional `<a class="urgent">` — contact rows (page-only)

## Examples

Six kitchen-sink files in `examples/` exercise every feature per type:

| file | what it shows | copy to |
| --- | --- | --- |
| `landing.md` | the (discarded) landing body and which frontmatter the build actually reads | `content/index.md` |
| `page.md` | section-splitting on `##`, the override pattern for `nav_label`/`h2_label`/`og_type` | `content/<slug>.md` |
| `post-note.md` | the default long-form post — lede, figures, footnotes, tables, defs, abbreviations | `content/posts/<YYYY-MM-DD>-<slug>.md` |
| `post-thought.md` | a `kind: thought` summary-only entry | `content/posts/<YYYY-MM-DD>-<slug>.md` |
| `post-reading.md` | a `kind: reading` citation entry | `content/posts/<YYYY-MM-DD>-<slug>.md` |
| `project.md` | a project with status, tags, method/results/open-questions H3 sections, versioning notes | `content/projects/<YYYY-MM-DD>-<slug>.md` |
| `topic.md` | a topic page (slug must match the tag) | `content/topics/<slug>.md` |

Each file carries `draft: true` so it would be excluded from the build even if accidentally placed in `content/`. Strip the comments and `draft: true` before publishing.

## Verifying

After `python build.py`, check:

1. The build output ends with `built N page(s) / M file(s); total <bytes>; delta <±>`, or `up to date; …` if nothing changed — in that case nothing was written and the footer keeps its date.
2. `docs/<your-new-url>/index.htm` exists at the URL you expected.
3. The footer byte-counter strip on the landing page reflects the build's `delta`.
4. Open the page in both light and dark themes (your OS preference, or the `html.theme-dark` / `html.theme-light` class on `<html>`) — colours, especially tag colours, are tuned per theme.

`python build.py --debug` writes a copy with an outline around every element to `docs-debug/` (git-ignored) and leaves `docs/` alone. A file in `docs/` that the build did not write is reported as a warning; static files belong in `assets/`.
