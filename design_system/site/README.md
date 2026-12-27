# YTHS Template

A static design system + site template for analytical, research, or log-style projects.
Built around a monospace voice, a calibrated chart vocabulary, and a strict 12-token palette.

---

## Quick start

1. Copy this folder into your project.
2. Open `index.html` in a browser. Everything works from the filesystem — no build step.
3. Edit tokens in `../../assets/default.css`, edit content in the `*.html` pages.

There is no JavaScript runtime on the canonical pages. The only JS in the
folder is a 12-line seed for the calendar heatmap on `widgets.html`.

---

## File map

### Foundation

The stylesheets live in `../../assets/` — the same files the published
site is built from — and the pages here link to them directly.

- `reset.css` — minimal browser reset
- `default.css` — tokens (color, type, spacing, radius, border, shadow, z-index, motion, breakpoints) + base layout
- `site.css` — shared chrome (header, nav, hero link, skip-link)

### System pages (the design system itself)
- `principles.html` — written design philosophy (9 commitments)
- `tokens.html` — every foundation token with samples + var names + values
- `glyphs.html` — ~70 curated Unicode marks across 10 semantic categories
- `widgets.html` — component library: palette, buttons, inputs, sliders, progress, tables, charts, heatmaps, density, networks, maps, figures, code, callouts, footnotes, disclosure, wayfinding
- `overlays.html` — tooltip, popover, modal, drawer, toast (4 variants), confirmation
- `states.html` — empty, loading skeleton, error, validation (across input, table, chart, card)
- `forms.html` — form primitive (label / control / helper), every field type, wizard, file upload, sticky actions
- `app.html` — full analytical-app shell (sidebar nav, header, filter bar, KPI tiles, tabs, datagrid, chart, side panel)

### Content pages (replace with your own)
- `index.html` — landing (research-log stream on a calibrated time axis)
- `archive.html` — flat list by month (alternative reading mode)
- `about.html` — info page with topic-rhythm sparklines and a horizontal career axis
- `post.html` — note detail page with footnotes-friendly prose
- `project-atlas.html` — project detail page (status, hero figure, method, data, outputs, questions, related)
- `topic-perception.html` — topic-detail page (frequency chart, co-occurrence, entries)
- `404.html` — not-found with a timeline-gap visual
- `colophon.html` — about-the-site, tech, palette, theme demo
- `imprint.html` — German legal page (§ 5 TMG) with placeholders
- `feed.xml` — Atom feed

---

## Theming

The site defers to the OS via `prefers-color-scheme`. To override explicitly,
add a class to `<html>`:

```html
<html class="theme-dark">   <!-- forces dark, regardless of OS -->
<html class="theme-light">  <!-- forces light, regardless of OS -->
```

Both palettes are defined in `default.css`. Twelve named tokens:

- **Semantic** — `--highlight` `--urgent` `--success` `--failure`
- **Accents** — `--accent-mustard` `--accent-cyan` `--accent-lavender` `--accent-pink`
- **Neutrals** — `--fg` `--grey-strong` `--grey-mid` `--grey-soft` `--bg`

---

## Customizing for your project

1. **Replace the wordmark.** Edit the `<h1>YTHS</h1>` in every page (or use
   find-and-replace). The wordmark is a hard-coded inline `<h1>` in `<main>`.

2. **Replace the brand color.** Change `--highlight` in the dark and light
   blocks of `default.css`. Every link hover, focus ring, and primary
   button picks it up.

3. **Replace the sister-site link.** In each page's `<header>`, the
   `<a class="hero-link" href="https://nuunamnir.com">` line — change the
   URL and the wordmark, or remove the anchor entirely.

4. **Pick your typeface.** The body font is set in `default.css` as
   `"Iosevka Nerd Font" …, monospace`. Replace the stack with your typeface;
   keep monospace as the final fallback so chart calibration survives a font
   miss.

5. **Tune the tokens.** Spacing, radius, shadow, motion live in `default.css`.
   Most components reach for them via `var(--…)` — change them once, the
   whole system follows.

6. **Throw out what you don't need.** Most content pages are demonstrations.
   Keep `index.html` and `widgets.html` as anchors; delete the rest.

---

## Principles, in one line

See `principles.html` for the long version. In a tweet:

> Calibration over decoration. Filled is present. Color is meaning. One axis
> per chart. Static first. Theme is OS-led. Accessibility built in. Glyph as
> punctuation. Links are forever.

---

## License

CC BY-NC-SA 4.0 for text and figures. MIT for code samples.
Replace this section with your own license when you ship.
