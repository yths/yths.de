---
# ─── REQUIRED ────────────────────────────────────────────────────────
title: "Example · thought"        # NOT shown in stream/archive for kind=thought —
                                  # the summary is rendered inline as italic instead.
                                  # Still appears in <title>, og:title, post header.
summary: "_Thoughts_ are summary-only entries — short, often a single observation. The summary IS the body of the entry in the stream and archive."

# ─── OPTIONAL ────────────────────────────────────────────────────────
kind: thought                     # Required to get the thought rendering — without
                                  # it the post falls back to "note". Renders compact
                                  # (80px) in the stream, no title, summary in italics.
                                  # In the archive, the title-link becomes the italic
                                  # summary text. In prev/next, the linked label is
                                  # also the italic summary.
tags: [perception, method]
read_minutes: 1                   # Optional for thoughts — shown if present.
draft: true
---

<!--
  AUTO-DERIVED FIELDS (do not set in frontmatter):
   · type ← any file under content/posts/ is a post.
   · slug ← filename's slug-tail.
   · date ← from the filename: YYYY-MM-DD[-HHMM]-<slug>.md.
-->


<!--
  WHY THOUGHTS DON'T NEED A LONG BODY
  ── In the stream timeline, build.py:556-560 emits only the summary
     (rendered with `render_inline`, so markdown emphasis survives).
  ── In the archive, build.py:712-716 uses the summary as the link text.
  ── In prev/next, the adjacent thought is rendered as italic summary.

  The body BELOW is still rendered on the post page itself (the
  /posts/<slug>/ route), so longer text is fine — just understand that
  the entry-card and archive-list views show only the summary.

  If you want a normal title + body in those listings, use kind=note.
-->

The body of a thought on its own page is still a full post. This paragraph appears at `/posts/example-thought/` under the title above.

It often makes sense to keep this brief — one or two paragraphs amplifying the summary. The summary is the contract with the timeline and archive; the body is the contract with the link.

> Convention is the residue of arguments no one keeps having.
