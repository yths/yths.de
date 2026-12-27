---
# ─── REQUIRED ────────────────────────────────────────────────────────
title: "Example · long-form note (kitchen sink)"
summary: "Every feature available to a `kind: note` post — lede, figures, footnotes, tables, defs, abbreviations, attr lists, smart typography, ## section headings."

# ─── OPTIONAL ────────────────────────────────────────────────────────
# kind: note                     # note | thought | reading. Posts default to
                                 # "note" rendering (build.py:1014):
                                 #   note    = title + summary + read_minutes in stream
                                 #   thought = inline italic summary, no title (post-thought.md)
                                 #   reading = "Read: …" citation line, contributes to sparkline
                                 # Only set this to override the default.
read_minutes: 8                  # int. Appears in stream + post header. For kind=reading
                                 # it also feeds the right-column reading sparkline.
tags: [perception, tools, method, misc-uncategorized]
                                 # Free-form list. Tags that have a topics/*.md page
                                 # render as <a> with topic color; tags without a
                                 # matching topic page render as <span class="t-misc">.

# ─── OPTIONAL · POST → PROJECT LINKAGE ───────────────────────────────
# project:           atlas-of-uncertain-coastlines
                                 # Set this to a project slug to attach the post
                                 # to that project. The post stays a regular post
                                 # in the timeline AND shows up on the project's
                                 # /projects/<slug>/ page in the Updates section.
# project_status:    archived    # Optional. Requires `project:`. From this
                                 # post's date forward, the project's effective
                                 # status flips to the new value. Renders as a
                                 # status-change chip on the Updates list.

# og_type: …                     # Optional override. Posts default to "article";
                                 # set only for a non-default Open Graph type.
# canonical: …                   # auto-derived; usually omit

draft: true
---

<!--
  AUTO-DERIVED FIELDS (do not set in frontmatter):
   · type ← any file under content/posts/ is a post.
   · slug ← filename's slug-tail (everything after the date/optional time prefix).
            For /posts/example-note/, name the file 2026-05-19-example-note.md.
   · date ← from the filename: YYYY-MM-DD[-HHMM]-<slug>.md. Examples:
              2026-05-19-example-note.md          (day-only)
              2026-05-19-1430-example-note.md     (with HHMM time)
            With HHMM, time renders as "DD Mon YYYY · HH:MM" in stream,
            post header, and archive.

  VERSIONING (optional): posts can also live in a subdirectory if they
  need snapshots —
    content/posts/<slug>/<YYYY-MM-DD>.md
    content/posts/<slug>/<YYYY-MM-DD-HHMM>.md
  Same rules as projects (see examples/project.md). Flat single-file
  posts (like this example) remain the common case.
-->


<p class="lede">A lede paragraph anchors the top of a long-form note. It uses a 2px left border and slightly larger type. Use it once, near the top, to set the thesis in the reader's eye before they scroll.</p>

A plain paragraph follows. Smart typography is on by default: en-dashes -- like this, em-dashes --- like this, "curly quotes", 'single curls', and ellipses… all just work. _Italic via underscore_ and **bold via stars** both render. Inline `code` is monospace.

Internal links use markdown syntax: [back to stream](../../index.htm) (paths are relative to the post's URL, so `../../` climbs to the docs root).

## A section heading (becomes <h3>)

<!--
  ⚠ POST BODIES DO **NOT** USE THE PAGE SECTION-SPLITTER.
  In a post template, `## foo` renders as a normal <h2 id="…"> inside
  .prose — there is no two-column gutter. Use H3 (`###`) for in-body
  section dividers; H2 is fine but reads visually similar.

  Compare:
    • page.template: `## foo` → grid <h2> in column 1 + prose in column 2
    • post.template: `## foo` → in-flow <h2> inside .prose
-->

The TOC extension still gives every `##` and `###` an `id="…"` so deep-links work: this section anchors at `#a-section-heading-becomes-h3`.

### A sub-heading (also <h3>)

A second paragraph. Lists work as expected:

- Item one
- Item two
  - nested item
- Item three

Ordered, with sane_lists honoring the starting number:

7. seven
8. eight
9. nine

## Tables, footnotes, defs, abbreviations

A small table:

| metric        |   value | unit |
| ------------- | ------: | :--- |
| draw rate     |     200 | / s  |
| coverage      |    99.2 | %    |
| p99 latency   |    14.3 | ms   |

Footnotes flow to a list at the bottom of the rendered HTML[^why-footnotes]. They can carry full markdown[^markdown-in-footnote].

[^why-footnotes]: Footnotes are useful for asides that would interrupt the flow of the main text. Markdown's `[^id]` syntax keeps the body readable.
[^markdown-in-footnote]: Including *emphasis*, [links](https://example.com), and code: `x = 42`.

Definition list (python-markdown `extra`):

posterior median
:   The 50th percentile of a posterior distribution; the dark line in
    a fan plot.

uncertainty band
:   The shaded region between two quantiles of the same posterior.

Abbreviations underline on hover: the SVG and PNG outputs are both vector- and raster-clean.

*[SVG]: Scalable Vector Graphics
*[PNG]: Portable Network Graphics

Attribute-list paragraph (note the trailing `{: …}` in source — applies a class to the previous block).

This sentence is bigger than the rest.{: .lede }

## Code blocks

Fenced:

```python
def banks_to_45(slopes: list[float]) -> float:
    """Cleveland's banking rule — pick an aspect ratio so the
    median absolute slope of segments approaches 45 degrees."""
    import math
    median = sorted(abs(s) for s in slopes)[len(slopes) // 2]
    return math.tan(math.radians(45)) / max(median, 1e-9)
```

Indented (4-space):

    # this is also a code block
    echo "no language hint"

## Figures (inline SVG, theme-aware)

<figure class="fig" aria-label="Banking to 45 degrees — two aspect ratios of the same series.">
  <svg viewBox="0 0 400 110" preserveAspectRatio="xMidYMid meet">
    <g transform="translate(20,12)">
      <line class="ln" x1="0" y1="0" x2="0" y2="80"/>
      <line class="ln" x1="0" y1="80" x2="150" y2="80"/>
      <polyline class="seq" points="10,72 35,52 60,48 85,28 110,16 140,4"/>
      <text class="ax" x="0" y="92">wide</text>
    </g>
    <g transform="translate(220,12)">
      <line class="ln" x1="0" y1="0" x2="0" y2="80"/>
      <line class="ln" x1="0" y1="80" x2="150" y2="80"/>
      <polyline class="seq" points="10,78 35,60 60,55 85,30 110,18 140,5"/>
      <text class="ax" x="0" y="92">banked</text>
    </g>
  </svg>
  <div class="lbl"><span>fig. 1</span><span>same data, two aspect ratios</span></div>
  <p class="cap">Banking to 45° brings the median segment slope to the midline of perceived discriminability. The data has not changed — only the chart's aspect ratio.</p>
</figure>

## Blockquotes

A plain markdown blockquote:

> "The greatest value of a picture is when it forces us to notice what we never expected to see."  
> — John Tukey, EDA, 1977.

A styled blockquote using the `.q` convention (raw HTML — markdown can't produce this):

<blockquote class="q">
  <p>For it is the nature of probability that we should be surprised by what is not improbable.</p>
  <footer><cite>Aristotle</cite> · <small>Rhetoric</small></footer>
</blockquote>

## Closing

A short closer often works better than a heading. The prev/next nav at the foot of the post is computed from the doc's position in the date-sorted stream (build.py::render_prev_next).
