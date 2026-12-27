---
# ─── REQUIRED ────────────────────────────────────────────────────────
title: "perception · yths"

# ─── OPTIONAL ────────────────────────────────────────────────────────
# summary: "Entries on perception — how readers actually see charts, defaults, and quantitative arguments."
                                  # Drives <meta description> + og:description.
                                  # Without it, the page title is used.

# og_type: article                # Optional override. Topics default to
                                  # "website" (only post/project default to
                                  # "article").
# canonical: "https://yths.de/topics/perception/"   # auto-derived; usually omit

draft: true
---

<!--
  AUTO-DERIVED FIELDS (do not set in frontmatter):
   · type ← any file under content/topics/ is a topic.
   · slug ← filename stem.

  ⚠ THE FILENAME (= slug) MUST MATCH the tag string used in posts/projects.
  build.py:1042 looks up the topic page by the tag value. The slug also
  determines the topic COLOR via TOPIC_COLORS (build.py:57-63). Slugs
  not in TOPIC_COLORS get var(--grey-strong) and the .t-misc class.
  Built-in colored slugs: perception, tools, method, uncertainty, cartography.
-->


<!--
  TOPIC PAGE LAYOUT (templates/topic.template)
  ── topic card: name + entry count + share-of-corpus
  ── monthly bar chart (last 12 months) of entries on this topic
  ── co-occurrence chips: tags that appear ALONGSIDE this one, with counts
  ── this prose body
  ── h2 "Entries" → ordered list of every post/project tagged with this topic

  Everything except this body is auto-computed by build.py from the
  full set of dated entries. Keep the body short and editorial — a
  paragraph or two explaining what the topic means and what kinds of
  entries belong here.
-->

How readers actually see charts, defaults, and quantitative arguments. The visual conventions that survive long after their justifications.

Entries tagged `perception` cover graphical perception research, the cognitive costs of bad defaults, and the specific failures of common chart types (truncated y-axes, dual-axis line charts, 3D bars).

### What belongs here

- Reading notes on graphical-perception literature (Cleveland, Tufte, Tversky).
- Empirical observations about how a specific chart was read or misread.
- Arguments for or against a default in a charting library.

### What does not

- Pure cartography → use `cartography` instead.
- Tooling implementation details without a perception angle → use `tools`.
