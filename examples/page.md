---
# ─── REQUIRED ────────────────────────────────────────────────────────
title: "Example · page kitchen sink"

# ─── OPTIONAL ────────────────────────────────────────────────────────
# summary: "Every page-template feature in one document — H2 section splitting, dl/blockquote/figure conventions, all markdown extras."
                                  # Drives <meta description> + og:description.
                                  # Without it, the page title is used.

# Default <h2> label for content that appears BEFORE the first ## heading.
# build.py:204-209 — if h2_label omitted, defaults to type.capitalize() ("Page").
# The slug (auto-derived from filename) is used as the <h2 id="…"> anchor.
h2_slug: overview                 # Optional override. Default: slug.
h2_label: Overview                # Optional override. Default: "Page".

nav_label: about                  # If exactly "about", this page appears in the
                                  # main nav (build.py::render_nav). Any other
                                  # value is informational only — only "about"
                                  # triggers the inclusion.

og_type: profile                  # Override. Default is "website" for pages
                                  # (and "article" for post/project). Set this
                                  # only when the page is something else, e.g.
                                  # the about page → "profile".
# canonical: "https://yths.de/example-page/"   # auto-derived; usually omit

draft: true
---

<!--
  AUTO-DERIVED FIELDS (do not set in frontmatter):
   · type ← any content/<slug>.md (except index.md) is a page.
   · slug ← filename stem. For /example-page/, name the file example-page.md.
-->


<!--
  PAGE BODY MODEL — build.py::split_body_into_sections (build.py:319-352)
  ── ## headings become <h2 id="…"> children of div.content. The grid CSS
     in templates/page.template puts each <h2> in column 1 and the prose
     that follows it in column 2.
  ── Anything BEFORE the first ## falls under the default section, whose
     <h2> uses {{h2_slug}}/{{h2_label}} from frontmatter.
  ── The toc extension auto-generates the id="…" (slugified from the
     heading text), depth 2-4.
-->

This first paragraph appears under the default `## Overview` heading because it precedes any explicit `##`. It uses smarty: -- → en-dash, --- → em-dash, "smart quotes" turn into curly quotes, and 'apostrophes' too.

A second paragraph showing _italic via underscore_, *italic via star*, **bold**, ***bold-italic***, `inline code`, and a [link to the stream](../index.htm).

## Markdown extras

Tables (python-markdown `extra`):

| feature      | extension   | notes                          |
| ------------ | ----------- | ------------------------------ |
| tables       | `extra`     | pipe syntax; alignment via `:` |
| footnotes    | `footnotes` | `[^1]` and `[^1]: …`           |
| def lists    | `extra`     | `term\n: definition`           |
| abbreviations| `extra`     | `*[ABBR]: expansion`           |
| attr lists   | `extra`     | `{: .class #id}`               |
| smart typo   | `smarty`    | dashes, quotes, ellipses…      |
| sane lists   | `sane_lists`| no list-restart surprises      |
| toc          | `toc`       | ids on h2-h4, depth 2-4        |

Definition list:

term
:   definition body, can wrap across lines and contain *emphasis*.

second term
:   another definition.

Footnotes go to a list at the document end[^one], and you can have several[^two].

[^one]: First footnote — full markdown is allowed inside.
[^two]: Second footnote.

Abbreviations underline on hover: the HIG conforms to WCAG.

*[HIG]: Human Interface Guidelines
*[WCAG]: Web Content Accessibility Guidelines

Attribute lists apply classes inline.{: .lede }

## Lists & code

Ordered list (sane_lists — starts where the number says):

3. third
4. fourth
5. fifth

Unordered:

- alpha
  - alpha.1
  - alpha.2
- beta
- gamma

Fenced code:

```python
def fib(n: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
```

Indented code also works:

    $ python build.py
    built 9 page(s); total 124356 bytes; delta +812

## Inline HTML conventions

The design system relies on a handful of hand-written wrappers that markdown can't produce. Use these verbatim.

<p class="lede">A lede paragraph sits flush-left with a 2px border on the inner side. Use exactly once near the top of a long page.</p>

<blockquote class="q">
  <p>The most important questions of life are, for the most part, really only problems of probability.</p>
  <footer><cite>Laplace</cite> · <small>Théorie analytique des probabilités</small> · <small>1812</small></footer>
</blockquote>

<dl class="contact">
  <dt>email</dt>   <dd><a href="mailto:hello@example.com">hello@example.com</a></dd>
  <dt>matrix</dt>  <dd><a href="https://matrix.to/#/@example:example.org">@example:example.org</a></dd>
  <dt>urgent</dt>  <dd><a class="urgent" href="mailto:911@example.com">911@example.com</a></dd>
</dl>

<figure class="fig" aria-label="Tiny demo figure with two stroked curves.">
  <svg viewBox="0 0 400 90" preserveAspectRatio="xMidYMid meet">
    <g transform="translate(20,12)">
      <line class="ln" x1="0" y1="0" x2="0" y2="60"/>
      <line class="ln" x1="0" y1="60" x2="360" y2="60"/>
      <polyline class="seq" points="0,55 60,40 120,42 180,28 240,20 300,18 360,10"/>
    </g>
  </svg>
  <div class="lbl"><span>fig. 1</span><span>demo</span></div>
  <p class="cap">Captions sit under .lbl. The svg uses currentColor so it respects light/dark themes.</p>
</figure>

## Notes for authors

The default page CSS sets `max-width: 62ch` on `.prose > p` and `.prose > h3` styling. Direct-child selectors — wrappers like `<figure>` or `<blockquote class="q">` keep their own styles.
