---
title: "On the persistence of truncated y-axes"
summary: "A bad default does not have to win each argument: it has only to never lose decisively. Correctness travels slower than convention."
tags: [perception, tools, method]
read_minutes: 4
---

<p class="lede">Truncated y-axes have outlived every effort to retire them. The convention is older than every contemporary critique of it, and yet the critiques are correct.</p>

The mechanism, I think, is that a bad default does not have to win each argument: it has only to never lose decisively. Correctness travels slower than convention, and the convention is built into the tool that draws the chart in the first place.

Below: the same series, plotted twice. The chart on the left obeys the default; the chart on the right starts at zero. The data is identical. The conclusion the eye reaches is not.

<figure class="fig" aria-label="Two small line charts of the same series, plotted with a truncated axis on the left and a zero-baseline axis on the right.">
  <svg viewBox="0 0 400 110" preserveAspectRatio="xMidYMid meet">
    <g transform="translate(20,12)">
      <line class="ln" x1="0" y1="0" x2="0" y2="80"/>
      <line class="ln" x1="0" y1="80" x2="150" y2="80"/>
      <polyline class="seq" points="10,72 35,52 60,48 85,28 110,16 140,4"/>
      <text class="ax" x="0" y="92">truncated y</text>
      <text class="ax" x="-2" y="78" text-anchor="end">2.10</text>
      <text class="ax" x="-2" y="4" text-anchor="end">2.18</text>
    </g>
    <g transform="translate(220,12)">
      <line class="ln" x1="0" y1="0" x2="0" y2="80"/>
      <line class="ln" x1="0" y1="80" x2="150" y2="80"/>
      <polyline class="seq" points="10,78 35,77 60,76 85,73 110,72 140,70"/>
      <text class="ax" x="0" y="92">y from zero</text>
      <text class="ax" x="-2" y="78" text-anchor="end">0</text>
      <text class="ax" x="-2" y="4" text-anchor="end">3</text>
    </g>
  </svg>
  <div class="lbl"><span>fig. 1</span><span>same series, two axes</span></div>
  <p class="cap">Both panels show six consecutive monthly measurements of the same quantity. The change is real, but small. On the left, the change occupies the whole chart; on the right, almost none of it.</p>
</figure>

None of this is novel — Cleveland, Tufte, every textbook says it. What I have not seen explained is why the correction has not stuck. My current best guess: the chart is rarely the unit of distribution. The screenshot is. And a screenshot rewards the version of the chart that makes the change visible. The default optimises for that.

The remedy, if there is one, is not a rule. It is a redesign of the tool — one where the y-axis decision is itself a defence the author has to write down. A small annotation: *this axis starts at 2.10 because…*. The cost is low. The discipline is uncomfortable.
