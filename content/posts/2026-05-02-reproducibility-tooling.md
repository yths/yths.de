---
title: "Reproducibility tooling for figures"
summary: "A small pipeline: every chart on this site builds from a checked-in script and a frozen dataset."
tags: [tools, method]
read_minutes: 6
---

<p class="lede">A small pipeline: every chart on this site builds from a checked-in script and a frozen dataset. Nothing on the page is drawn by hand.</p>

The motivation is mundane: I have seen too many figures whose source nobody can reconstruct six months later. The remedy is not heroic — it is to make the source the same artifact as the chart.

The pipeline is three steps. First, each figure has a tiny script that reads a frozen dataset and writes an SVG. Second, the script and dataset are committed to the repository alongside the page that embeds the SVG. Third, the build runs the script if its inputs changed, otherwise reads the cached SVG. The whole thing is dumb and fast.

There is one rule worth writing down: *no chart without a script*. If a figure cannot be regenerated from a committed script, it does not ship.
