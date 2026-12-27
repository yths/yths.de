---
# ─── REQUIRED ────────────────────────────────────────────────────────
title: "Example · project kitchen sink"
summary: "A demonstration project showing status badge, started-date, method H3 sections, parameter tables, and the auto-generated `related entries` section."

# ─── OPTIONAL ────────────────────────────────────────────────────────
# kind: project                   # Implicit for type=project. Override to one of
                                  # {note, thought, reading} only if you want the
                                  # project to render differently in the stream.

status: ongoing                   # "ongoing" | "archived". Anything-not-"archived"
                                  # gets `class="badge"`; "archived" adds `archived`
                                  # for the muted styling (build.py:1054).

tags: [cartography, uncertainty, tools]
                                  # Projects use the SAME tag namespace as posts.
                                  # The `related entries` block at the bottom is
                                  # built from any post/project sharing ≥1 tag
                                  # (build.py::render_related_entries).

read_minutes: 0                   # Optional. Projects usually omit this — the project
                                  # status line ("project page · ongoing") replaces it
                                  # in the stream when read_minutes is unset
                                  # (build.py:571-573).

# canonical: …                    # auto-derived; usually omit

draft: true
---

<!--
  AUTO-DERIVED FIELDS (do not set in frontmatter):
   · type ← any file under content/projects/ is a project.
   · slug ← filename's slug-tail (flat) or parent dir name (versioned).
   · date ← from the filename. The project's date is shown as
            "started DD Mon YYYY" in the status meta row
            (build.py:1057-1060) and drives stream ordering.

  Filename forms:
    content/projects/<YYYY-MM-DD[-HHMM]>-<slug>.md   ← flat, single-version
    content/projects/<slug>/<YYYY-MM-DD[-HHMM]>.md   ← versioned snapshot
-->

<p class="lede">Project pages are long-form. They typically open with a lede that names the question being asked, follow with a figure or two showing the artifact, and then break out method, results, and open questions under H3 headings.</p>

<!--
  PROJECT TEMPLATE LAYOUT (templates/project.template)
  ── crumbs row → optional snapshot banner → ctx strip → status row
                → header (title + tags)
  ── prose body (this markdown)
  ── prev/next nav (adjacent entries in the global stream)
  ── h2 "Updates" → chronology of this project's snapshots + linked posts
  ── h2 "Related" → list of posts/projects sharing tags

  ─── VERSIONING (optional) ───
  A project can be a single flat file (this one) OR a subdirectory with
  one snapshot file per update:

    content/projects/2026-03-01-foo.md       ← flat, single-version
    content/projects/foo/2026-04-13.md       ← first snapshot
    content/projects/foo/2026-05-19-1430.md  ← later snapshot (= canonical at /projects/foo/)

  Rules:
   · Filename inside a subdirectory must be `YYYY-MM-DD.md` or
     `YYYY-MM-DD-HHMM.md` (no slug tail; slug = parent dir name).
   · Flat files must be `YYYY-MM-DD[-HHMM]-<slug>.md`.
   · The newest-dated snapshot is rendered TWICE: at /projects/foo/ and
     at /projects/foo/<latest-date>/ (both files contain the same bytes;
     <link rel=canonical> points to the versioned URL).
   · Each snapshot appears as its own stream-timeline entry. The oldest
     defaults to `kind: project`; subsequent ones default to `kind: update`.
   · Older snapshot pages show a banner pointing readers to the latest.
   · A slug must not appear both as a flat file AND a subdirectory.
-->


<p class="lede">Project pages are long-form. They typically open with a lede that names the question being asked, follow with a figure or two showing the artifact, and then break out method, results, and open questions under H3 headings.</p>

<!--
  PROJECT TEMPLATE LAYOUT (templates/project.template)
  ── crumbs row → optional snapshot banner → ctx strip → status row
                → header (title + tags)
  ── prose body (this markdown)
  ── prev/next nav (adjacent entries in the global stream)
  ── h2 "Updates" → chronology of this project's snapshots + linked posts
  ── h2 "Related" → list of posts/projects sharing tags

  ─── VERSIONING (optional) ───
  A project can be a single flat file (this one) OR a subdirectory with
  one snapshot file per update:

    content/projects/2026-03-01-foo.md       ← flat, single-version
    content/projects/foo/2026-04-13.md       ← first snapshot
    content/projects/foo/2026-05-19-1430.md  ← later snapshot (= canonical at /projects/foo/)

  Rules:
   · Filename inside a subdirectory must be `YYYY-MM-DD.md` or
     `YYYY-MM-DD-HHMM.md` (no slug tail; slug = parent dir name).
   · Flat files must be `YYYY-MM-DD[-HHMM]-<slug>.md`.
   · If `slug:` is set in frontmatter it must equal the parent dir name
     (versioned) or override the filename's slug-tail (flat).
   · The newest-dated snapshot is rendered TWICE: at /projects/foo/ and
     at /projects/foo/<latest-date>/ (both files contain the same bytes;
     <link rel=canonical> points to the versioned URL).
   · Each snapshot appears as its own stream-timeline entry. The oldest
     defaults to `kind: project`; subsequent ones default to `kind: update`.
   · Older snapshot pages show a banner pointing readers to the latest.
   · A slug must not appear both as a flat file AND a subdirectory.
-->

<figure class="fig" aria-label="Demo figure for the project page.">
  <svg viewBox="0 0 600 90" preserveAspectRatio="none">
    <g style="stroke: currentColor;" fill="none" stroke-width="0.6" opacity="0.4">
      <path d="M0,52 C80,48 160,56 240,48 320,40 400,54 480,38 560,28 600,42 600,42"/>
      <path d="M0,52 C80,50 160,52 240,52 320,48 400,56 480,42 560,32 600,36 600,36"/>
      <path d="M0,52 C80,54 160,48 240,56 320,54 400,48 480,48 560,40 600,32 600,32"/>
    </g>
    <path d="M0,52 C80,50 160,52 240,52 320,48 400,52 480,42 560,32 600,34 600,34"
          style="stroke: currentColor;" fill="none" stroke-width="1.4"/>
  </svg>
  <div class="lbl"><span>fig. 1 · prototype output</span><span>3 draws + posterior median</span></div>
  <p class="cap">A short caption explaining what the figure shows. The SVG uses <code>currentColor</code> so it renders in both light and dark themes.</p>
</figure>

### Method

A paragraph describing the approach. For every tile / sample / pass / etc., the same procedure runs:

1. sample a parameter from its prior,
2. evaluate the cost function,
3. record the draw, weight, and provenance.

Method-parameter tables are the conventional way to summarise configuration in a project body:

| parameter         | value                                  |
| ----------------- | -------------------------------------- |
| tide model        | NOAA harmonics, seasonal · hour-of-day |
| draws / tile      | 200                                    |
| resolution range  | 10 m – 250 m                           |
| cpu               | ~3.4 s / tile, single core             |
| output format     | svg, vector, theme-aware               |

### Results

A short paragraph naming what worked. Then a few bullets:

- The posterior median is stable across reseeds within the documented confidence interval.
- Edge tiles converge slower; their per-tile budget should be doubled.
- The 90% interval is the right default for the legend — 95% is overconfident at print size.

### Open questions

Open questions are encouraged on projects — they signal the work is alive.

- How should the legend express that the dark line is a posterior median, not the artifact itself?
- What is the right unit for the uncertainty band — meters, or sample-set quantile?
- Do readers accept a probabilistic boundary at print scale, or only on screen where they can zoom?

### Provenance

Footnotes work in projects too[^data-source].

[^data-source]: Data extracted from the public NOAA tide harmonics on 2026-03-01. Code and intermediate artifacts are not yet published.
