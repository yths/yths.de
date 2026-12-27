This project uses the YTHS design template.

# Design system
- Read principles.html for the rules (calibration over decoration, filled = present, color is meaning, etc.)
- Read tokens.html before introducing any new value (color / spacing / radius / motion).
- Read glyphs.html before introducing any new symbolic mark.
- Read widgets.html before introducing any new component — chances are it exists.

# Constraints
- The canonical pages are static. No JavaScript runtime unless explicitly asked.
- Theme follows OS via prefers-color-scheme; never hard-code a hex — use var(--token).
- Every component must design its empty / loading / error states (see states.html).
- Add id="..." slugs to every <h2> so sections are linkable.

# When extending
- New page: copy an existing one with the same role (post.html for content, app.html for shell).
- New widget: add to widgets.html with a usage caption.
- New token: define in assets/default.css :root, document in tokens.html.