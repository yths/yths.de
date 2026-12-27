---
# ─── REQUIRED ────────────────────────────────────────────────────────
title: "Tukey · Exploratory Data Analysis"
summary: "Tukey, _Exploratory Data Analysis_, 1977 — stem-and-leaf, five-number summaries, the discipline of looking before testing."
                                  # For kind=reading, write the summary as a CITATION
                                  # line: "Author, _Title_, Year — short note."
                                  # That format renders well in the stream's
                                  # "Read: …" line (build.py:562-566).

# ─── OPTIONAL ────────────────────────────────────────────────────────
kind: reading                     # Required to get the reading rendering.
                                  # Compact stream entry (80px) with "Read: <summary>"
                                  # text, NO title in the stream. Title still shows in
                                  # the post header.

read_minutes: 240                 # MINUTES SPENT READING (cumulative, this session).
                                  # IMPORTANT for kind=reading: this value is bucketed
                                  # per week and drives the reading sparkline column
                                  # on the landing page (build.py::render_reading_sparkline).
                                  # The sparkline x-axis rounds up to the next whole
                                  # hour, min 1h; a single 240-min entry will dominate
                                  # its week.

tags: [method, perception]
draft: true
---

<!--
  AUTO-DERIVED FIELDS (do not set in frontmatter):
   · type ← any file under content/posts/ is a post.
   · slug ← filename's slug-tail.
   · date ← from the filename: YYYY-MM-DD[-HHMM]-<slug>.md.
-->


<!--
  KIND=READING IS A LOG ENTRY, NOT A REVIEW.
  ── Stream: "Read: <summary>" — no title, just the citation.
  ── Archive: full title link with topic chips.
  ── Reading sparkline: this entry's read_minutes is added to its
     weekly bucket and plotted as area+line in the right column of the
     landing page.

  Keep the body short: a paragraph or two of takeaways is the
  norm — the citation IS the payload. For deeper engagement, write
  a kind=note post that references the reading.
-->

A second pass through Tukey. The opening chapters on stem-and-leaf displays still feel modern — they're the cheapest data-summary tool ever invented and they survive the transition to the screen better than most plots.

Two takeaways worth keeping:

- The book's argument is that *exploration* is a distinct activity from confirmation, and that the tools should be different. Most modern dashboards conflate the two.
- Five-number summaries are still the right resting place for a univariate distribution when you cannot show the full thing.
