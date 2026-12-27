---
# ─── REQUIRED ────────────────────────────────────────────────────────
title: "yths · stream"            # used in <title>, og:title, meta description fallback

# ─── OPTIONAL ────────────────────────────────────────────────────────
# summary: "…"                    # drives <meta description> and og:description.
                                  # Without it, the page title is used.
# og_type: article                # optional override. Default: "article" for
                                  # post/project, "website" elsewhere.
# canonical: "https://yths.de/"   # auto-derived from SITE_BASE_URL + url_path; usually omit

draft: true                       # REMOVE to publish — but only one landing may exist!
---

<!--
  AUTO-DERIVED FIELDS (do not set in frontmatter):
   · type     ← content/index.md is always the landing.
   · slug     ← landing routes to "/"; slug is not used.
   · nav_label ← landing's nav entry is always labelled "stream"
                 (hardcoded in build.py::render_nav).

  THE LANDING BODY IS NOT RENDERED.

  build.py wires landing → {{stream_timeline}} only. The
  markdown below is parsed but discarded. To change what appears on
  the landing page, edit:
    • templates/landing.template (HTML scaffolding)
    • build.py::render_stream_timeline   (axis, density, entries, cumulative)
    • build.py::render_topic_stream      (right column: topics over time)
    • build.py PX_PER_DAY, ENTRY_GAP_PX, ENTRY_HEIGHT_*  (vertical layout)

  Entries shown on the timeline come from every doc with
  type ∈ {post, project}. The date comes from the filename
  (see examples/post-note.md and examples/project.md).

  The stream's vertical axis: today at top, oldest at bottom.
  PX_PER_DAY=12 → each day ≈ 12px. Anti-overlap is enforced by
  per-kind heights (thought 80px, reading 80px, note 140px, project 140px,
  update 120px) plus a 2-line CSS clamp on the summary text.
-->
