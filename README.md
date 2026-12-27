# yths.de

A static site generator for a research log, and the site it builds:
[yths.de](https://yths.de). You write markdown; `build.py` turns it into a
small, fast, JavaScript-free site whose pages double as charts of the
writing itself.

![The stream: every entry on a time axis, with posts per week, a cumulative count and a topic river](screenshots/stream.png)

## Quickstart

Requires Python 3.11 or newer.

```
git clone https://github.com/yths/yths.de.git
cd yths.de
pip install -r requirements.txt
python build.py
```

```
built; 16 page(s); total 147855 bytes; delta +147855
```

Open `docs/index.htm` in a browser. Every link is relative, so the site
works straight from the filesystem — no local server needed.

### Write your first post

Create `content/posts/2026-06-01-hello.md`:

```markdown
---
title: "Hello"
summary: "One or two sentences shown in the stream and in link previews."
tags: [method]
---

The body is ordinary markdown.
```

Run `python build.py` again. The post is now at
`docs/posts/hello/index.htm`, at the top of the stream, in the archive,
and on the `method` topic page.

## What you get

### Stream

The landing page lists every dated entry on a vertical time axis, newest
first. Beside the entries it draws posts per week, a cumulative entry
count, and a river of topics that widens where a theme recurs.

### Posts

A post shows its position among all entries ("you are here"), its kind,
date, reading time and tags, then the body, then links to the previous
and next entry.

![A post page with its context strip, tags and an inline SVG figure](screenshots/post.png)

Three kinds of post share one folder:

| `kind` | in the stream | use it for |
| --- | --- | --- |
| `note` (default) | title, summary, reading time | long-form writing |
| `thought` | the summary alone, in italics | a short remark |
| `reading` | "Read: …" followed by the summary | a citation for something you read |

### Topics

A tag becomes a topic as soon as `content/topics/<tag>.md` exists. The
topic page shows how many entries carry the tag, their share of the whole
log, a bar per month for the last twelve months, the tags that occur
alongside it, and the entries themselves. Every tag gets a stable colour
that is used wherever it appears.

![A topic page with monthly bars, co-occurring tags and its entries](screenshots/topic.png)

### Projects

A project is a page with a status (`ongoing` or `archived`), a list of
updates, and related entries that share a tag with it.

![A project page with status badge, updates and related entries](screenshots/project.png)

Projects can be versioned. Put one file per snapshot into a folder:

```
content/projects/atlas/2026-04-13.md        first snapshot
content/projects/atlas/2026-05-19.md        later snapshot
```

Each snapshot keeps its own URL (`/projects/atlas/2026-04-13/`) and its
own stream entry; the newest is also served at `/projects/atlas/`, and
older ones carry a banner linking to it. A post can attach itself to a
project with `project: atlas`, and change the project's status from that
day on with `project_status: archived`.

### Archive

`/archive/` is generated for you: every entry, grouped by year and month.

![The archive, grouped by month](screenshots/archive.png)

### Pages

Any other markdown file directly in `content/` becomes a plain page at
`/<name>/`. Its `##` headings become labelled sections. A page with
`nav_label: about` is added to the navigation.

### On every page

- **Light and dark themes** that follow the operating system.
- **No JavaScript.** Charts are inline SVG and CSS.
- **One stylesheet**, merged and minified from the three files in `assets/`.
- **Minified HTML** with canonical URL, description and Open Graph tags.
- **A footer that measures the site:** when it last changed, the last five
  size changes, and its total size in bytes.

  ```
  This website was modified on 2026-12-27 07:36 and its size is ┬┬┴┬┴ 147855 bytes.
  ```

## Content reference

Where a file sits decides what it is:

| file | becomes | URL |
| --- | --- | --- |
| `content/index.md` | the stream | `/` |
| `content/<name>.md` | a page | `/<name>/` |
| `content/posts/<YYYY-MM-DD>-<slug>.md` | a post | `/posts/<slug>/` |
| `content/projects/<YYYY-MM-DD>-<slug>.md` | a project | `/projects/<slug>/` |
| `content/projects/<slug>/<YYYY-MM-DD>.md` | a project snapshot | `/projects/<slug>/<date>/` |
| `content/topics/<tag>.md` | a topic | `/topics/<tag>/` |

The date comes from the filename. Add a time as `YYYY-MM-DD-HHMM` when
the order within a day matters.

Frontmatter keys:

| key | applies to | meaning |
| --- | --- | --- |
| `title` | everything | required |
| `summary` | posts, projects | required; also the page description |
| `tags` | posts, projects | list of tags |
| `kind` | posts | `note`, `thought` or `reading` |
| `read_minutes` | posts | reading time shown with the entry |
| `status` | projects | `ongoing` (default) or `archived` |
| `project`, `project_status` | posts | attach the post to a project |
| `nav_label: about` | pages | add the page to the navigation |
| `h2_label`, `h2_slug` | pages | heading for text before the first `##` |
| `og_type`, `canonical` | everything | override the generated metadata |
| `draft: true` | everything | leave the file out of the build |

The body supports tables, fenced code, footnotes, definition lists,
abbreviations and smart punctuation, plus raw HTML for figures and
pull-quotes.

The complete authoring guide is [content/help.md](content/help.md)
(published at `/help/`). [examples/](examples/) holds one commented
starting file per content type.

## Building

| command | result |
| --- | --- |
| `python build.py` | builds the site into `docs/` |
| `python build.py --debug` | builds a copy into `docs-debug/` with an outline around every element, for layout work |

The build stops with a message naming the file if content is invalid — a
missing title or summary, a malformed filename, an unknown `kind`, or a
post that refers to a project that does not exist.

Building again without changes reports `up to date` and writes nothing.
Files you place in `docs/` yourself are reported and left alone; static
files that should be published belong in `assets/`.

## Publishing

Pushing to `main` runs the tests, builds the site and deploys it to
GitHub Pages (`.github/workflows/ci.yml`). `docs/` is not committed.

To publish your own copy:

1. In the repository settings, set **Pages → Source** to **GitHub Actions**.
2. Set your domain in `assets/CNAME`, in `SITE_BASE_URL` in `build.py`,
   and in the `curl` line of the workflow.
3. Replace the files in `content/` with your own and push.

## Customising

| to change | edit |
| --- | --- |
| colours, type, spacing | `assets/default.css` |
| header and navigation styling | `assets/site.css` |
| the page skeleton shared by all pages | `templates/base.template` |
| the layout of one content type | `templates/<type>.template` |
| topic colour order, timeline spacing, site URL | constants at the top of `build.py` |
| navigation links | `render_nav` in `build.py` |

[design_system/site/](design_system/site/) documents the visual language
— principles, tokens, glyphs and widgets — as browsable pages; open
`design_system/site/system.html`.

## Repository layout

```
content/        markdown sources
templates/      base.template plus one template per content type
assets/         stylesheets, favicon, CNAME
examples/       commented sample file per content type
design_system/  design reference pages
tests/          test suite for build.py
build.py        the generator
```

## Development

```
pip install -r requirements-dev.txt
pytest
ruff check .
```
