#!/usr/bin/env python3
"""Build the yths.de static site from content/*.md + templates/*.template.

Markdown sources in content/ carry YAML frontmatter; type, slug and date
come from the file's location. Each doc fills the template of its type
(landing / page / post / archive / topic / project), which is placed in
the shared page skeleton, base.template. Computed regions (the stream
timeline, archive year-groups, topic bars, post context strip,
prev/next, etc.) are produced by pure-Python renderers operating on the
loaded docs.

Static assets (favicon, CNAME) live in assets/ and are copied verbatim
into docs/; the CSS sources are merged and minified into style.css.

Time-based charts are anchored to the newest entry's date, not the wall
clock, so the output depends only on the sources.

The footer on every page carries: the UTC timestamp of the last build
that changed the output, up to the last 5 size-change entries (one new
entry pushed per changing build, oldest evicted), and the total size of
the generated site, footers included. That footer is the build's only
state: it is read back from docs/index.htm (which CI fetches from the
live site) and carried over when the site is otherwise unchanged.

docs/ is build output and not committed; CI builds and deploys it.

Run from anywhere; paths resolve relative to this file.
"""
from __future__ import annotations

import hashlib
import html
import math
import re
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import markdown
import yaml

# ──────────────────────── paths & constants ────────────────────────

ROOT = Path(__file__).resolve().parent

# Templates use {{name}} placeholders. The footer slot of the base template is
# filled last, once the size of the whole site is known.
VAR_RE = re.compile(r"\{\{(\w+)\}\}")
FOOTER_SLOT = "{{footer}}"

# The footer of the previous build is the build's only persistent state; these
# read it back out of docs/index.htm (in CI: out of the live site's landing page).
FOOTER_DATE_RE = re.compile(r'<time class="content_modification_date" datetime="([^"]+)"')
CONTENT_DIGEST_RE = re.compile(r'<p data-digest="([0-9a-f]{16})">')
CONTENT_SIZE_RE = re.compile(r'<data class="content_size" value="(\d{8})"')
CHANGE_RE = re.compile(
    r'<data class="(content_added|content_changed|content_removed)(?: content)? *"'
    r' value="([+\-=]\d{6})"'
)

VALID_KINDS = {"note", "thought", "reading", "project", "update"}

# Type is derived from the file's location under content/, not frontmatter.
TYPE_BY_PARENT = {"posts": "post", "projects": "project", "topics": "topic"}


def derive_type(parts: tuple[str, ...]) -> str | None:
    """Map a content-relative path to a doc type. Returns None if the path
    does not fit any supported layout."""
    if parts == ("index.md",):
        return "landing"
    if len(parts) == 1:
        return "page"
    if parts[0] in TYPE_BY_PARENT and len(parts) in (2, 3):
        return TYPE_BY_PARENT[parts[0]]
    return None

# Content types that support the subdirectory versioning convention.
# A file at `content/<dir>/<slug>/<YYYY-MM-DD>.md` is treated as a snapshot
# of the slug at that date. Other types are flat-file only.
VERSIONED_PARENTS = {"projects", "posts"}
# Filename stems carry the publication date (and optional time) for posts
# and project snapshots. Format: YYYY-MM-DD[-HHMM][-<slug-tail>]. The
# slug-tail is required for flat posts/projects (the slug lives there),
# forbidden for versioned snapshots (the parent dir is the slug).
STEM_DATETIME_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})(?:-(\d{2})(\d{2}))?(?:-(.+))?$"
)

# ─── Topic colours ───
# Three hue families (cyan, violet, magenta), each a 5-step ramp light→dark.
# A topic slot is theme-aware: on a light background it uses a darker shade of
# its family (legible on white), on a dark background a lighter shade (legible
# on #322f2f). Each family yields three slots (rank r): light bg → shade r+2,
# dark bg → shade r. That keeps every slot distinct *within* each theme while
# using all five shades, and is emitted as CSS light-dark() so the colour
# follows the active theme automatically. SLOT_ORDER (below) reorders the nine
# slots farthest-first in OKLab so the first topics are the most distinct.
TOPIC_FAMILIES = [
    ["#71dbe0", "#50bfc3", "#229ca0", "#007c7f", "#016165"],  # cyan
    ["#c5bcff", "#a9a0f4", "#877ece", "#685fac", "#534894"],  # violet
    ["#f9a8ee", "#dc8dd0", "#b66cac", "#944e8b", "#7a3873"],  # magenta
]
TOPIC_SLOTS = [(fam[r + 2], fam[r]) for fam in TOPIC_FAMILIES for r in range(3)]  # (light, dark)

# Stable assignment order. Colours never shift as long as you APPEND new
# topics here — each existing topic keeps its slot (and thus its colour).
# Topics absent from this list fall back to a stable hash into the slots.
TOPIC_ORDER = [
    "perception",
    "tools",
    "method",
    "uncertainty",
    "cartography",
]

SITE_BASE_URL = "https://yths.de"

# ──────────────────────── debug mode ────────────────────────
#
# Activate with `python build.py --debug`. Draws a coloured outline
# around every element in every rendered page so layout boxes are
# visible at a glance. Uses `outline` (not `border`) so it doesn't
# perturb layout. Six descendant-depth selectors rotate through the
# rainbow so nesting depth is readable by colour alone.
#
# Debug builds are written to docs-debug/ (git-ignored), never to docs/,
# so they cannot leak into the published site or its size history.

DEBUG_STYLES = """  <style id="debug-bounds">
    /* Bounding boxes — added by build.py --debug. */
    *           { outline: 1px solid hsla(  0, 90%, 55%, 0.45); }
    * *         { outline: 1px solid hsla( 50, 95%, 55%, 0.45); }
    * * *       { outline: 1px solid hsla(120, 70%, 50%, 0.45); }
    * * * *     { outline: 1px solid hsla(180, 80%, 50%, 0.45); }
    * * * * *   { outline: 1px solid hsla(225, 80%, 60%, 0.45); }
    * * * * * * { outline: 1px solid hsla(295, 75%, 60%, 0.45); }
  </style>
"""

# Stream / timeline tuning. Heights are estimates of how much vertical
# space an entry actually consumes when rendered; values are tuned so
# adjacent entries don't overlap when summaries wrap to 2-3 lines.
PX_PER_DAY = 12
ENTRY_GAP_PX = 24
ENTRY_PAD_TOP = 36
# Vertical room one month label needs on the date axis: one line of the 0.8em
# label at the body's 1.5 line-height (~19px), rounded up. Used to stack month
# labels so an early-in-the-month boundary can't collide with the label above.
MONTH_LABEL_PX = 20
ENTRY_HEIGHT_THOUGHT = 80   # no title, ~1-2 lines of prose
ENTRY_HEIGHT_READING = 80   # no title, citation line (may wrap to 2-3 lines)
ENTRY_HEIGHT_NOTE = 140     # title + 2-line summary + read time
ENTRY_HEIGHT_PROJECT = 140  # title + 2-line summary + status line
ENTRY_HEIGHT_UPDATE = 120   # project snapshot update — slightly more compact than note

Change = tuple[str, int]  # (klass, signed value clamped to ±999_999)


# ──────────────────────── HTML / CSS minification ────────────────────────
#
# Both minifiers are intentionally regex-based and run inside `build.py`
# rather than pulling in a dependency.

_MINIFY_PRESERVE_RE = re.compile(
    r'(<pre[^>]*>.*?</pre>'
    r'|<style[^>]*>.*?</style>'
    r'|<script[^>]*>.*?</script>'
    r'|<textarea[^>]*>.*?</textarea>)',
    re.DOTALL | re.IGNORECASE,
)
_MINIFY_COMMENT_RE = re.compile(r'<!--.*?-->', re.DOTALL)
_MINIFY_WS_RE = re.compile(r'\s+')
_BLOCK_TAGS = (
    "html","head","body","header","footer","main","nav","section","article",
    "aside","div","ol","ul","li","h1","h2","h3","h4","h5","h6","figure",
    "figcaption","blockquote","table","thead","tbody","tr","td","th","dl",
    "dt","dd","p","hr","form","fieldset","title","meta","link",
)
_MINIFY_BLOCK_BOUND_RE = re.compile(
    r'>\s+<(?=/?(?:' + '|'.join(_BLOCK_TAGS) + r')\b)',
    re.IGNORECASE,
)


def minify_html(html: str) -> str:
    """Collapse whitespace, strip HTML comments, drop whitespace between
    block-level tag boundaries. Preserves <pre>, <style>, <script>,
    <textarea> content verbatim, and preserves single spaces between
    inline elements so text never collapses ("word word" never becomes
    "wordword")."""
    parts: list[str] = []
    cursor = 0
    for m in _MINIFY_PRESERVE_RE.finditer(html):
        parts.append(_minify_chunk(html[cursor:m.start()]))
        parts.append(m.group(0))
        cursor = m.end()
    parts.append(_minify_chunk(html[cursor:]))
    return ''.join(parts)


def _minify_chunk(s: str) -> str:
    s = _MINIFY_COMMENT_RE.sub('', s)
    s = _MINIFY_WS_RE.sub(' ', s)
    s = _MINIFY_BLOCK_BOUND_RE.sub('><', s)
    return s.strip()


def minify_css(css: str) -> str:
    """Strip comments, collapse whitespace, tighten punctuation. Keeps
    spaces inside function calls like color-mix(in oklab, …) and
    clamp(1rem, 2vw, 2rem) because punctuation-tightening only fires
    around the structural delimiters { } : ; , > + ~."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.DOTALL)
    css = re.sub(r'\s+', ' ', css)
    css = re.sub(r'\s*([{}:;,>+~])\s*', r'\1', css)
    css = re.sub(r';}', '}', css)
    return css.strip()


# ──────────────────────── data model ────────────────────────


@dataclass
class Doc:
    src: Path
    type: str
    slug: str
    title: str
    date: datetime | None = None
    summary: str = ""
    kind: str | None = None
    tags: list[str] = field(default_factory=list)
    status: str | None = None
    read_minutes: int | None = None
    canonical: str = ""
    nav_label: str | None = None
    h2_slug: str = ""
    h2_label: str = ""
    og_type: str = "website"
    body_md: str = ""
    body_html: str = ""
    out_path: Path | None = None
    url_path: str = ""
    # Versioning fields (populated by the snapshot loader; flat-file docs
    # use the defaults so every existing code path keeps working).
    version: str | None = None                   # "YYYY-MM-DD" for snapshots, None for flat
    is_canonical: bool = True                    # True for flat + latest snapshot; False for older
    parent_slug: str | None = None               # equals slug for versioned snapshots
    extra_out_paths: list[Path] = field(default_factory=list)  # extra write targets (canonical mirror)
    # Post→project linkage (set on regular posts; None elsewhere).
    project_link: str | None = None              # frontmatter `project:` on a post
    project_status_change: str | None = None     # frontmatter `project_status:` on a post

    @property
    def kind_name(self) -> str:
        """The kind used for display and styling; posts default to "note"."""
        return self.kind or "note"

    @property
    def date_human(self) -> str:
        if not self.date:
            return ""
        if self.date.hour or self.date.minute:
            return self.date.strftime("%d %b %Y · %H:%M")
        return self.date.strftime("%d %b %Y")

    @property
    def date_iso(self) -> str:
        if not self.date:
            return ""
        if self.date.hour or self.date.minute:
            return self.date.strftime("%Y-%m-%d %H:%M")
        return self.date.strftime("%Y-%m-%d")


# ──────────────────────── frontmatter & loading ────────────────────────


def parse_frontmatter(text: str, src: Path) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines(keepends=True)
    if lines[0].rstrip("\n") != "---":
        return {}, text
    end = None
    for i in range(1, len(lines)):
        if lines[i].rstrip("\n") == "---":
            end = i
            break
    if end is None:
        sys.exit(f"{src}: unterminated frontmatter")
    body = "".join(lines[end + 1 :])
    fm_text = "".join(lines[1:end])
    meta = yaml.safe_load(fm_text) or {}
    return meta, body


def parse_stem_datetime(stem: str) -> tuple[datetime | None, str | None]:
    """Extract (datetime, slug-tail) from a filename stem.

    Returns (None, None) if the stem has no leading date. Time is optional
    (4-digit HHMM block); slug-tail is whatever follows.
    """
    m = STEM_DATETIME_RE.match(stem)
    if not m:
        return None, None
    y, mo, d, hh, mm, tail = m.groups()
    try:
        dt = datetime(int(y), int(mo), int(d), int(hh or 0), int(mm or 0))
    except ValueError:
        return None, None
    return dt, tail


def load_docs(content_dir: Path, docs_dir: Path) -> list[Doc]:
    if not content_dir.is_dir():
        sys.exit(f"missing content dir: {content_dir}")
    docs: list[Doc] = []
    # Track versioned snapshots so we can post-process them as groups.
    # Key: (type, slug). Value: list of Doc, populated in walk order.
    versioned: dict[tuple[str, str], list[Doc]] = {}
    # Track which slugs appear as flat-file projects/posts so we can
    # detect ambiguity with subdirectory variants.
    flat_slugs: dict[tuple[str, str], Path] = {}

    for md_path in sorted(content_dir.rglob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(text, md_path)
        if meta.get("draft"):
            continue

        parts = md_path.relative_to(content_dir).parts
        t = derive_type(parts)
        if t is None:
            sys.exit(
                f"{md_path}: unsupported layout. Allowed: content/index.md, "
                f"content/<page>.md, content/{{posts,projects,topics}}/…"
            )
        # Versioned snapshot: content/<parent>/<slug>/<YYYY-MM-DD[-HHMM]>.md
        is_versioned = len(parts) == 3 and parts[0] in VERSIONED_PARENTS

        title = meta.get("title")
        if not title:
            sys.exit(f"{md_path}: missing title")

        # Slug + version + date derivation. Posts and projects encode their
        # publication date (and optional HHMM time) in the filename; other
        # types have no date.
        version: str | None = None
        stem_dt: datetime | None = None
        stem_tail: str | None = None
        if is_versioned:
            stem_dt, stem_tail = parse_stem_datetime(md_path.stem)
            if stem_dt is None or stem_tail is not None:
                sys.exit(
                    f"{md_path}: versioned files must be named "
                    f"YYYY-MM-DD.md or YYYY-MM-DD-HHMM.md"
                )
            slug = md_path.parent.name
            if meta.get("slug") and str(meta["slug"]) != slug:
                sys.exit(
                    f"{md_path}: frontmatter slug={meta['slug']!r} does not match "
                    f"parent dir {slug!r}"
                )
            version = md_path.stem
        elif t in ("post", "project"):
            stem_dt, stem_tail = parse_stem_datetime(md_path.stem)
            if stem_dt is None or not stem_tail:
                sys.exit(
                    f"{md_path}: type={t} files must be named "
                    f"YYYY-MM-DD-<slug>.md or YYYY-MM-DD-HHMM-<slug>.md"
                )
            slug = meta.get("slug") or stem_tail
        else:
            slug = meta.get("slug") or md_path.stem

        d = Doc(src=md_path, type=t, slug=str(slug), title=str(title), body_md=body)
        d.summary = str(meta.get("summary") or "")
        d.tags = [str(x) for x in (meta.get("tags") or [])]
        d.status = meta.get("status")
        d.read_minutes = meta.get("read_minutes")
        d.nav_label = meta.get("nav_label")
        d.og_type = str(
            meta.get("og_type")
            or ("article" if t in ("post", "project") else "website")
        )
        d.date = stem_dt

        # Versioning fields
        if is_versioned:
            d.version = version
            d.parent_slug = d.slug

        # Kind default: snapshots default to "update" except the first
        # (oldest) one — that decision is deferred to the post-walk pass
        # because we don't yet know which is oldest. Set None as a sentinel
        # and finalize below.
        d.kind = meta.get("kind") or (
            None if is_versioned
            else ("project" if t == "project" else None)
        )

        # Post→project linkage fields
        if t == "post":
            if meta.get("project"):
                d.project_link = str(meta["project"])
            if meta.get("project_status"):
                d.project_status_change = str(meta["project_status"])

        # Validate per-type requirements
        if t in ("post", "project"):
            if not d.summary:
                sys.exit(f"{md_path}: type={t} requires `summary`")
            if d.kind and d.kind not in VALID_KINDS:
                sys.exit(f"{md_path}: kind={d.kind!r} not in {sorted(VALID_KINDS)}")
            if d.kind == "update" and not is_versioned:
                sys.exit(
                    f"{md_path}: kind='update' only valid on subdirectory snapshots"
                )

        # Default h2 slug / label
        d.h2_slug = str(meta.get("h2_slug") or d.slug)
        if meta.get("h2_label"):
            d.h2_label = str(meta["h2_label"])
        else:
            d.h2_label = t.capitalize() if t != "landing" else "Stream"

        # Routing
        if t == "landing":
            d.url_path = "/"
            d.out_path = docs_dir / "index.htm"
        elif t == "page":
            d.url_path = f"/{d.slug}/"
            d.out_path = docs_dir / d.slug / "index.htm"
        elif t == "post":
            if is_versioned:
                d.url_path = f"/posts/{d.slug}/{version}/"
                d.out_path = docs_dir / "posts" / d.slug / version / "index.htm"
            else:
                d.url_path = f"/posts/{d.slug}/"
                d.out_path = docs_dir / "posts" / d.slug / "index.htm"
        elif t == "project":
            if is_versioned:
                d.url_path = f"/projects/{d.slug}/{version}/"
                d.out_path = docs_dir / "projects" / d.slug / version / "index.htm"
            else:
                d.url_path = f"/projects/{d.slug}/"
                d.out_path = docs_dir / "projects" / d.slug / "index.htm"
        elif t == "topic":
            d.url_path = f"/topics/{d.slug}/"
            d.out_path = docs_dir / "topics" / d.slug / "index.htm"

        d.canonical = str(meta.get("canonical") or (SITE_BASE_URL + d.url_path))

        if is_versioned:
            versioned.setdefault((t, d.slug), []).append(d)
        elif t in ("post", "project"):
            flat_slugs[(t, d.slug)] = md_path

        docs.append(d)

    # Post-walk pass: resolve versioned-group state (canonical mirror,
    # is_canonical, default kinds for snapshots) and validate ambiguity.
    for (t, slug), snapshots in versioned.items():
        if (t, slug) in flat_slugs:
            sys.exit(
                f"{snapshots[0].src.parent}: slug {slug!r} appears both as a "
                f"flat file ({flat_slugs[(t, slug)]}) and as a subdirectory. "
                f"Use one convention or the other, not both."
            )
        snapshots.sort(key=lambda d: d.date)
        latest = snapshots[-1]
        latest.is_canonical = True
        latest.extra_out_paths.append(
            docs_dir / (t + "s") / slug / "index.htm"
        )
        for older in snapshots[:-1]:
            older.is_canonical = False
        # Finalize default kind for each snapshot: oldest defaults to
        # "project" / today's default for posts; subsequent default to
        # "update". Explicit frontmatter kind wins.
        for i, snap in enumerate(snapshots):
            if snap.kind:  # explicit
                continue
            if i == 0:
                snap.kind = "project" if t == "project" else None
            else:
                snap.kind = "update"

    # Cross-validation: project_link references real project slug.
    project_slugs = {d.slug for d in docs if d.type == "project" and d.is_canonical}
    for d in docs:
        if d.project_status_change and not d.project_link:
            sys.exit(
                f"{d.src}: project_status requires project: to also be set"
            )
        if d.project_link and d.project_link not in project_slugs:
            sys.exit(
                f"{d.src}: project={d.project_link!r} does not match any "
                f"project slug. Known projects: {sorted(project_slugs)}"
            )

    return docs


def make_archive_doc(docs_dir: Path) -> Doc:
    return Doc(
        src=Path("<archive>"),
        type="archive",
        slug="archive",
        title="yths · archive",
        h2_slug="archive",
        h2_label="Archive",
        summary="Every entry, grouped by month — the flat-list reading mode of the stream.",
        og_type="website",
        url_path="/archive/",
        out_path=docs_dir / "archive" / "index.htm",
        canonical=SITE_BASE_URL + "/archive/",
        nav_label="archive",
    )


# ──────────────────────── markdown rendering ────────────────────────


def render_markdown(text: str) -> str:
    return markdown.markdown(
        text,
        extensions=["extra", "smarty", "footnotes", "sane_lists", "toc"],
        extension_configs={"toc": {"toc_depth": "2-4", "permalink": False}},
    )


def render_inline(text: str) -> str:
    """Render a short text (e.g. a summary) as inline HTML, converting
    markdown emphasis like _italic_ / **bold** while still escaping
    everything else. Drops the <p>…</p> wrapper python-markdown adds."""
    if not text:
        return ""
    out = markdown.markdown(text, extensions=["smarty"]).strip()
    if out.startswith("<p>") and out.endswith("</p>"):
        out = out[3:-4]
    return out


# ──────────────────────── shared helpers ────────────────────────


def root_prefix(url_path: str) -> str:
    """The '../' prefix needed to climb from a page back to the docs root.

    "/"            → ""        (landing sits at the docs root)
    "/about/"      → "../"     (1 segment deep)
    "/posts/foo/"  → "../../"  (2 segments deep)
    """
    segments = [s for s in url_path.split("/") if s]
    return "../" * len(segments)


def linkify(root: str, sub_path: str) -> str:
    """Build a relative href from the page's root prefix to a docs-relative subpath.

    `sub_path` is the part after the leading slash, e.g. "about/" or
    "posts/foo/". The empty string means the docs root itself.

    All paths are resolved to an explicit `index.htm` so that links work
    both over HTTP (with directory-index resolution) and via `file://`
    (which does not auto-resolve directory URLs).
    """
    if not sub_path:
        return (root + "index.htm") if root else "index.htm"
    if sub_path.endswith("/"):
        return root + sub_path + "index.htm"
    return root + sub_path


def _hex_to_oklab(h: str) -> tuple[float, float, float]:
    """sRGB hex → OKLab, for perceptual colour distance."""
    def lin(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = lin(int(h[1:3], 16)), lin(int(h[3:5], 16)), lin(int(h[5:7], 16))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def _farthest_first(points: list[tuple[float, float, float]]) -> list[int]:
    """Index order in which every prefix is the most perceptually distinct
    subset of that size: seed with the two most distant points, then greedily
    append whichever remaining point is farthest (max-min) from those already
    chosen. Deterministic."""
    n = len(points)

    def d2(i: int, j: int) -> float:
        return sum((points[i][k] - points[j][k]) ** 2 for k in range(3))

    i0, j0 = max(((i, j) for i in range(n) for j in range(i + 1, n)),
                 key=lambda p: d2(*p))
    order = [i0, j0]
    remaining = [k for k in range(n) if k not in order]
    while remaining:
        nxt = max(remaining, key=lambda r: min(d2(r, c) for c in order))
        order.append(nxt)
        remaining.remove(nxt)
    return order


def _slot_rep(slot: tuple[str, str]) -> tuple[float, float, float]:
    """OKLab midpoint of a slot's light & dark variants — a representative for
    ordering that respects distinctness in both themes."""
    a, b = _hex_to_oklab(slot[0]), _hex_to_oklab(slot[1])
    return tuple((a[k] + b[k]) / 2 for k in range(3))  # type: ignore[return-value]


SLOT_ORDER = [TOPIC_SLOTS[i] for i in _farthest_first([_slot_rep(s) for s in TOPIC_SLOTS])]
_TOPIC_INDEX = {slug: i for i, slug in enumerate(TOPIC_ORDER)}


def topic_color(slug: str) -> str:
    """Stable, theme-aware colour for a topic: its farthest-first slot by
    position in TOPIC_ORDER (unlisted topics get a deterministic hash slot),
    emitted as light-dark(light-bg shade, dark-bg shade)."""
    idx = _TOPIC_INDEX.get(slug)
    if idx is None:
        idx = int(hashlib.md5(slug.encode("utf-8")).hexdigest()[:8], 16)
    light, dark = SLOT_ORDER[idx % len(SLOT_ORDER)]
    return f"light-dark({light}, {dark})"


def topic_url(slug: str, topics: set[str], root: str) -> str | None:
    return linkify(root, f"topics/{slug}/") if slug in topics else None


SECTION_H2_RE = re.compile(r'<h2\b[^>]*>.*?</h2>', re.DOTALL)
H2_INNER_RE = re.compile(r'<h2\b[^>]*>(.*?)</h2>', re.DOTALL)
TAG_RE = re.compile(r'<[^>]+>')


def collect_h2_labels(docs: list[Doc]) -> list[str]:
    """Every <h2> label that will be rendered into the gutter column of any
    page. Includes per-doc h2_label (set by frontmatter or defaulted from
    type), the static second-section labels in project/topic templates,
    and every ## heading in page bodies."""
    labels: list[str] = []
    for d in docs:
        if d.type == "landing":
            continue  # landing has no gutter h2 in the same sense; it does
                       # render "Stream" but in the same column logic
        labels.append(d.h2_label)
        if d.type == "project":
            labels.append("Related")
            labels.append("Updates")
        if d.type == "topic":
            labels.append("Entries")
        if d.type == "page" and d.body_html:
            for m in H2_INNER_RE.finditer(d.body_html):
                text = html.unescape(TAG_RE.sub("", m.group(1))).strip()
                if text:
                    labels.append(text)
    # Landing's "Stream" is in the same gutter column too
    labels.append("Stream")
    return labels


def compute_gutter_ch(docs: list[Doc]) -> int:
    """Width (in ch) for the H2 gutter column, computed as the longest
    label length + 1 (for the ::after trailing period). With Iosevka
    (monospace) and text-transform: uppercase, 1 character = 1 ch, so
    a character count is a faithful width."""
    labels = collect_h2_labels(docs)
    longest = max((len(label) for label in labels), default=5)
    return longest + 1  # +1 for the "." appended by div.content > h2::after


def split_body_into_sections(body_html: str, default_label: str, default_slug: str) -> str:
    """Turn flat markdown HTML into grid-aligned <h2> + <div class="prose"> pairs.

    Markdown ## headings (rendered as <h2 id="...">…</h2> via the `toc`
    extension) become direct children of div.content so the grid CSS
    places each h2 in column 1 and the following content in column 2.
    If the body has no <h2>, the whole body is wrapped under the
    default h2 from frontmatter so even single-section pages get a
    gutter label.
    """
    matches = list(SECTION_H2_RE.finditer(body_html))
    if not matches:
        return (
            f'<h2 id="{default_slug}">{html.escape(default_label)}</h2>\n'
            f'<div class="prose">\n{body_html}\n</div>'
        )

    parts: list[str] = []
    # Any content before the first <h2> falls under the default section
    if matches[0].start() > 0:
        prefix = body_html[: matches[0].start()].strip()
        if prefix:
            parts.append(f'<h2 id="{default_slug}">{html.escape(default_label)}</h2>')
            parts.append(f'<div class="prose">\n{prefix}\n</div>')

    for i, m in enumerate(matches):
        section_start = m.end()
        section_end = matches[i + 1].start() if i + 1 < len(matches) else len(body_html)
        section_html = body_html[section_start:section_end].strip()
        parts.append(m.group())
        if section_html:
            parts.append(f'<div class="prose">\n{section_html}\n</div>')

    return "\n".join(parts)


def render_topics_inline(tags: list[str], topics_with_pages: set[str], root: str) -> str:
    """Topics row used in post/project headers and entry rows.

    Every chip inlines its `--c` token so curated and auto-colored tags
    share the same downstream CSS (`.topics a::before { color: var(--c) }`
    etc.) — no per-tag stylesheet rule is needed.
    """
    parts = []
    for tag in tags:
        color = topic_color(tag)
        url = topic_url(tag, topics_with_pages, root)
        if url:
            parts.append(f'<a style="--c:{color};" href="{url}">{html.escape(tag)}</a>')
        else:
            parts.append(f'<span style="--c:{color};">{html.escape(tag)}</span>')
    return "".join(parts)


def prev_month(d: datetime) -> datetime:
    """First day of the month before `d`'s month."""
    return datetime(d.year - 1, 12, 1) if d.month == 1 else datetime(d.year, d.month - 1, 1)


def next_month(d: datetime) -> datetime:
    """First day of the month after `d`'s month."""
    return datetime(d.year + 1, 1, 1) if d.month == 12 else datetime(d.year, d.month + 1, 1)


# ──────────────────────── entry lists ────────────────────────
#
# Archive, topic pages and project pages all list entries as the same
# row: date, kind dot, title, and one trailing cell that differs per list.


def entry_title(d: Doc) -> str:
    """An entry's display title. Thoughts have no title of their own, so
    their summary stands in, in italics."""
    if d.kind_name == "thought":
        return f"<em>{render_inline(d.summary or d.title)}</em>"
    return html.escape(d.title)


def render_entry_row(
    d: Doc, root: str, trailer: str, *, date_fmt: str = "%d %b %Y", link: bool = True
) -> str:
    when = d.date.strftime(date_fmt) if d.date else ""
    if link:
        href = linkify(root, d.url_path.lstrip("/"))
        title = f'<a class="title" href="{href}">{entry_title(d)}</a>'
    else:  # the page the reader is already on
        title = f"<strong>{entry_title(d)}</strong>"
    return (
        f'<li data-kind="{d.kind_name}">\n'
        f'  <span class="when">{when}</span>\n'
        f'  <span class="dot"></span>\n'
        f'  {title}\n'
        f'  {trailer}\n'
        f'</li>'
    )


def render_entry_list(rows: list[str], css_class: str) -> str:
    return f'<ol class="{css_class}">\n' + "\n".join(rows) + "\n</ol>"


def kind_label(d: Doc) -> str:
    return f'<span class="kind-lbl">{d.kind_name}</span>'


EMPTY_NOTE = '<p style="color:var(--grey-mid);">{}</p>'


# ──────────────────────── nav ────────────────────────


def render_nav(current_url: str, page_docs: list[Doc], root: str) -> str:
    """Header block: top nav + sister-site hero link.

    Nav items: stream, archive, about, then connect. About is included
    if a doc with nav_label="about" exists.
    """
    items: list[tuple[str, str, str]] = [
        ("/", "stream", linkify(root, "")),
        ("/archive/", "archive", linkify(root, "archive/")),
    ]
    for d in page_docs:
        if d.type == "page" and d.nav_label == "about":
            items.append((d.url_path, d.nav_label, linkify(root, d.url_path.lstrip("/"))))
            break

    parts: list[str] = []
    for canonical, label, href in items:
        cls = ' class="current"' if canonical == current_url else ""
        parts.append(f'<a{cls} href="{href}">{html.escape(label)}</a>')

    nav_inner = '<span class="sep">·</span>'.join(parts)
    nav_inner += (
        '<span class="sep">·</span>'
        '<a class="urgent" href="mailto:yannik&#64;yths.de">connect</a>'
    )

    return (
        '<header>\n'
        '  <nav class="site" aria-label="Main navigation">\n'
        f'    {nav_inner}\n'
        '  </nav>\n'
        '  <a class="hero-link" href="https://nuunamnir.com" rel="noopener">art portfolio</a>\n'
        '</header>'
    )


# ──────────────────────── stream timeline ────────────────────────


def stream_entries(docs: list[Doc]) -> list[Doc]:
    """All dated entries (posts, projects, plus future thoughts/readings), date desc."""
    es = [d for d in docs if d.type in ("post", "project") and d.date]
    return sorted(es, key=lambda d: d.date, reverse=True)


def render_stream_timeline(docs: list[Doc], today: datetime) -> str:
    entries = stream_entries(docs)
    if not entries:
        return '<div class="timeline" aria-label="empty stream"></div>'

    root = ""  # the landing page sits at the docs root
    oldest = entries[-1].date
    days_total = max((today - datetime(oldest.year, oldest.month, 1)).days + 7, 30)
    stage_height = days_total * PX_PER_DAY

    # Position each entry: max(days_back * PX_PER_DAY, prev_bottom + gap).
    # Track the height per-entry so the gap floor matches actual content.
    def entry_height(d: Doc) -> int:
        kind = d.kind or "note"
        if kind == "thought":
            return ENTRY_HEIGHT_THOUGHT
        if kind == "reading":
            return ENTRY_HEIGHT_READING
        if kind == "project":
            return ENTRY_HEIGHT_PROJECT
        if kind == "update":
            return ENTRY_HEIGHT_UPDATE
        return ENTRY_HEIGHT_NOTE

    positions: list[int] = []
    bottom = ENTRY_PAD_TOP - ENTRY_GAP_PX
    for d in entries:
        want = max(ENTRY_PAD_TOP, (today - datetime(d.date.year, d.date.month, d.date.day)).days * PX_PER_DAY)
        top = max(want, bottom + ENTRY_GAP_PX)
        positions.append(top)
        bottom = top + entry_height(d)
    stage_height = max(stage_height, bottom + 24)

    # ─── col 1: axis (months, weekly ticks, today line) ───
    axis_parts = ['<div class="col-head" style="right:0.5rem; text-align:right;">date</div>']
    # Month labels sit at the TOP of each month's segment (axis goes
    # today → oldest, top → bottom). Current month sits at top:0 with
    # the year; each older month sits at the position where its
    # *successor* started (i.e. the boundary between the two months).
    # The current month carries the year on a second line, so its label is two
    # text-lines tall; every other label is one line. Early in a month the
    # previous month's true boundary is only a day or two below the top — not
    # enough room for the year line — so labels are clamped to never overlap the
    # one above them (draw at max(true_top, previous_label_bottom)). Months are
    # normally hundreds of px apart, so this only nudges the first label or two
    # near the top; everything below keeps its true date position.
    current_label = today.strftime("%b").upper()
    axis_parts.append(
        f'<div class="month" style="top:0px;">{current_label} <small>{today.year}</small></div>'
    )
    last_label_bottom = 2 * MONTH_LABEL_PX  # current label spans two lines (month + year)
    cursor = datetime(today.year, today.month, 1)
    oldest_month_start = datetime(oldest.year, oldest.month, 1)
    while cursor > oldest_month_start:
        top_px = (today - cursor).days * PX_PER_DAY
        cursor = prev_month(cursor)
        draw_y = max(top_px, last_label_bottom)
        axis_parts.append(
            f'<div class="month" style="top:{draw_y}px;">{cursor.strftime("%b").upper()}</div>'
        )
        last_label_bottom = draw_y + MONTH_LABEL_PX

    # Weekly ticks every 7 days
    tick_y = 0
    while tick_y <= stage_height:
        axis_parts.append(f'<div class="week" style="top:{tick_y}px;"></div>')
        tick_y += 7 * PX_PER_DAY
    axis_parts.append('<div class="today" style="top:0px;"></div>')
    axis_html = (
        f'<div class="axis" style="height:{stage_height}px;">\n'
        + "\n".join("        " + p for p in axis_parts)
        + "\n      </div>"
    )

    # ─── col 2: density bars (entries per week) ───
    week_buckets: dict[int, int] = {}
    for d in entries:
        days_back = (today - datetime(d.date.year, d.date.month, d.date.day)).days
        week_idx = days_back // 7
        week_buckets[week_idx] = week_buckets.get(week_idx, 0) + 1
    # Scale bars against a baseline of 3 posts/week so sparse data
    # doesn't render every bar at 100% width. If actual max exceeds 3,
    # the scale follows it.
    max_in_week = max(max(week_buckets.values()), 3) if week_buckets else 3
    density_parts = ['<div class="col-head" style="left:0;">posts/wk</div>']
    for week_idx, count in sorted(week_buckets.items()):
        top_px = week_idx * 7 * PX_PER_DAY
        width_pct = round(count / max_in_week * 100)
        density_parts.append(
            f'<div class="bar" style="top:{top_px}px; width:{width_pct}%;"></div>'
        )
    density_html = (
        f'<div class="density" style="height:{stage_height}px;" aria-label="Posts per week.">\n'
        + "\n".join("        " + p for p in density_parts)
        + "\n      </div>"
    )

    # ─── col 3: cumulative line + entries ───
    n = len(entries)
    # Cumulative SVG path: step path from oldest (bottom) to newest (top)
    # x = 380 - i * 8  (or scaled to fit)
    cum_pts: list[tuple[int, int]] = []
    for i, pos in enumerate(positions):  # entries are date desc; positions[0] is newest, at small y
        x = 380 - i * 8
        # Each entry contributes a step at its y position
        cum_pts.append((x, pos))
    # Build path: M x0,0  L x0,y0  L x1,y0  L x1,y1  ...
    path_d = []
    if cum_pts:
        path_d.append(f"M {cum_pts[0][0]},0")
        prev_y = 0
        for x, y in cum_pts:
            path_d.append(f"L {x},{prev_y}")
            path_d.append(f"L {x},{y}")
            prev_y = y
    cum_path = " ".join(path_d)

    stage_inner: list[str] = ['<div class="col-head" style="left:0;">entries · cumulative</div>']
    stage_inner.append(
        f'<svg class="cumulative" viewBox="0 0 400 {stage_height}" preserveAspectRatio="none" '
        f'aria-label="Cumulative entries.">'
    )
    stage_inner.append(f'  <path d="{cum_path}" />')
    stage_inner.append(f'  <text x="378" y="11" text-anchor="end">{n}</text>')
    if cum_pts:
        x_old, y_old = cum_pts[-1]
        stage_inner.append(f'  <text x="{x_old - 10}" y="{y_old + 14}" text-anchor="end">0</text>')
        stage_inner.append('  <line class="step" x1="380" y1="0" x2="0" y2="0"/>')
        stage_inner.append(f'  <line class="step" x1="{x_old}" y1="{y_old}" x2="0" y2="{y_old}"/>')
    stage_inner.append("</svg>")

    for d, top in zip(entries, positions):
        kind = d.kind or "note"
        # When label: "DD Mon" or "DD Mon · HH:MM"
        if d.date.hour or d.date.minute:
            when = d.date.strftime("%d %b · %H:%M")
        else:
            when = d.date.strftime("%d %b")
        # Body shape depends on kind
        if kind == "thought":
            stage_inner.append(
                f'<article data-kind="thought" style="top:{top}px;">\n'
                f'  <div class="when">{when}</div>\n'
                f'  <p>{render_inline(d.summary or d.title)}</p>\n'
                f'</article>'
            )
        elif kind == "reading":
            stage_inner.append(
                f'<article data-kind="reading" style="top:{top}px;">\n'
                f'  <div class="when">{when}</div>\n'
                f'  <p>Read: {render_inline(d.summary or d.title)}</p>\n'
                f'</article>'
            )
        else:
            more = ""
            if d.read_minutes:
                more = f'<span class="more">~{d.read_minutes} min</span>'
            elif kind == "project":
                more = f'<span class="more">project page · {html.escape(d.status or "ongoing")}</span>'
            elif kind == "update":
                # Snapshot updates show their parent project's slug + status.
                project_label = html.escape(d.parent_slug or d.slug)
                status_label = html.escape(d.status or "ongoing")
                more = f'<span class="more">update · {project_label} · {status_label}</span>'
            entry_href = linkify(root, d.url_path.lstrip("/"))
            stage_inner.append(
                f'<article data-kind="{kind}" style="top:{top}px;">\n'
                f'  <div class="when">{when}</div>\n'
                f'  <h3><a href="{entry_href}">{html.escape(d.title)}</a></h3>\n'
                f'  <p>{render_inline(d.summary)}</p>\n'
                f'  {more}\n'
                f'</article>'
            )
    stage_html = (
        f'<div class="stage" style="height:{stage_height}px;">\n'
        + "\n".join("        " + line for line in "\n".join(stage_inner).splitlines())
        + "\n      </div>"
    )

    # ─── col 4: topic stream (entry-anchored topic flow) ───
    topics_html = render_topic_stream(entries, positions, stage_height)

    return (
        f'<div class="timeline">\n'
        f'      {axis_html}\n'
        f'      {density_html}\n'
        f'      {stage_html}\n'
        f'      {topics_html}\n'
        f'    </div>'
    )


# ──────────────────────── topic stream ────────────────────────


def render_topic_stream(entries: list[Doc], positions: list[int], stage_height: int) -> str:
    """Topic flow as a slim, flowing streamgraph anchored to the entries.

    Sampled at each entry's own y-position (not weekly buckets), so the
    river tracks the cards exactly and never paints above the newest entry
    or below the oldest. Each topic is a smooth band, stacked and centred
    on x=50 in a 0..100 viewBox (preserveAspectRatio=none → the column
    width); a band's half-width is its tag-count at that entry, so it
    swells where a theme recurs and tapers to nothing where it lapses.
    Eased tails (smoothstep) extend a short cap above the newest entry and a
    long trailing tail below the oldest, thinning the river to a fine point.
    Boundaries are cubic-bezier smoothed; colours come from topic_color().
    """
    UNTAGGED = "·untagged"
    empty = (
        f'<div class="topic-stream" style="height:{stage_height}px;" aria-label="Topics over time.">\n'
        f'        <div class="col-head" style="left:0;">topics</div>\n'
        f'      </div>'
    )

    # One sample per entry, at its card position; count its tags.
    samples: list[tuple[float, dict[str, int]]] = []
    totals: dict[str, int] = {}
    for d, y in zip(entries, positions):
        counts: dict[str, int] = {}
        for tag in (d.tags or [UNTAGGED]):
            counts[tag] = counts.get(tag, 0) + 1
            totals[tag] = totals.get(tag, 0) + 1
        samples.append((float(y), counts))

    if not samples:
        return empty
    samples.sort(key=lambda s: s[0])

    # Stable global order so each topic keeps a consistent band in the
    # stack (the flow then reads as continuous vertical streams). Most
    # frequent first; "·untagged" always on the outside.
    order = sorted(totals, key=lambda t: (t == UNTAGGED, -totals[t], t))

    max_total = max((sum(c.values()) for _, c in samples), default=0) or 1
    unit = 66.0 / max_total  # slim: a single-tag entry stays a narrow ribbon
    GAP = 5.0  # background sliver inset between adjacent bands (viewBox units)

    def widths_of(counts: dict[str, int], scale: float) -> dict[str, float]:
        return {t: counts.get(t, 0) * unit * scale for t in order}

    def smoothstep(s: float) -> float:  # 0→0, 1→1, gentle at both ends
        return s * s * (3.0 - 2.0 * s)

    # Lavish curling tails. Both ends trail off the viewport as vine-like
    # tendrils: the adjacent entry's composition tapers along a long curve
    # whose centre drifts sideways (a sine arc, amplitude growing outward), and
    # a gradient mask (below) dissolves the whole tail to transparent toward
    # each tip. wsamples carries (y, float widths, centre-x).
    first_y, first_counts = samples[0]
    last_y, last_counts = samples[-1]
    STEPS = 28
    AMP = 46.0                                  # sideways reach of the curl
    LOOPS = 3.5                                 # number of curls along a tail
    top_len = first_y + 300.0                   # tip far above the viewport
    bot_len = (stage_height - last_y) + 380.0   # tip far below the viewport
    top_tip = first_y - top_len
    bot_tip = last_y + bot_len

    def drift(s: float, direction: float) -> float:
        # Loopy curl whose amplitude eases in from zero (smoothstep) so the
        # tendril leaves the body with no sideways kick, then loops outward.
        return direction * AMP * smoothstep(s) * math.sin(s * math.pi * LOOPS)

    wsamples: list[tuple[float, dict[str, float], float]] = []
    for i in range(STEPS, 0, -1):               # top tendril: tip → entry
        s = i / STEPS
        wsamples.append((first_y - s * top_len,
                         widths_of(first_counts, 1.0 - smoothstep(s)),
                         50.0 + drift(s, -1.0)))
    for y, counts in samples:                   # body, centred on x=50
        wsamples.append((y, widths_of(counts, 1.0), 50.0))
    for i in range(1, STEPS + 1):               # bottom tendril: entry → tip
        s = i / STEPS
        wsamples.append((last_y + s * bot_len,
                         widths_of(last_counts, 1.0 - smoothstep(s)),
                         50.0 + drift(s, 1.0)))

    wsamples.sort(key=lambda s: s[0])
    nb = len(samples)                       # body samples sit between the tails
    body_start, body_end = STEPS, STEPS + nb - 1

    ys = [y for y, _, _ in wsamples]
    left: dict[str, list[float]] = {t: [] for t in order}
    right: dict[str, list[float]] = {t: [] for t in order}
    for _, w, cx in wsamples:
        x = cx - sum(w.values()) / 2.0
        for t in order:
            wid = w[t]
            if wid > 0:
                # Inset each present band so the page background shows through
                # as an airy gap; thin tail bands keep a proportional sliver so
                # the taper still reaches a true point.
                inset = min(GAP / 2.0, wid * 0.35)
                left[t].append(x + inset)
                right[t].append(x + wid - inset)
            else:
                left[t].append(x)
                right[t].append(x)
            x += wid

    def ht_segs(pts: list[tuple[float, float]]) -> str:
        # Horizontal-tangent beziers: smooth vertical flow for the body, where
        # bands change width but barely drift sideways — organic, no scallop.
        out = []
        for i in range(1, len(pts)):
            x0, y0 = pts[i - 1]
            x1, y1 = pts[i]
            dy = (y1 - y0) / 2.0
            out.append(f"C {x0:.1f},{y0 + dy:.0f} {x1:.1f},{y1 - dy:.0f} {x1:.1f},{y1:.0f}")
        return " ".join(out)

    def cr_segs(pts: list[tuple[float, float]]) -> str:
        # Centripetal Catmull-Rom: tangents follow the curve so the sideways
        # curling tails stay smooth (no scalloping); √distance knots avoid the
        # overshoot plain Catmull-Rom shows. Assumes current point is pts[0].
        n = len(pts)
        if n < 2:
            return ""
        p = (
            [(2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1])]
            + list(pts)
            + [(2 * pts[-1][0] - pts[-2][0], 2 * pts[-1][1] - pts[-2][1])]
        )

        def knot(tk, a, b):
            d = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.25
            return tk + (max(1e-06, d))

        def tangent(a, b, c, ta, tb, tc):
            return (
                (b[0] - a[0]) / (tb - ta) - (c[0] - a[0]) / (tc - ta) + (c[0] - b[0]) / (tc - tb),
                (b[1] - a[1]) / (tb - ta) - (c[1] - a[1]) / (tc - ta) + (c[1] - b[1]) / (tc - tb),
            )

        out = []
        for i in range(1, n):
            p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
            t0 = 0.0
            t1 = knot(t0, p0, p1)
            t2 = knot(t1, p1, p2)
            t3 = knot(t2, p2, p3)
            m1 = tangent(p0, p1, p2, t0, t1, t2)
            m2 = tangent(p1, p2, p3, t1, t2, t3)
            d = (t2 - t1) / 3.0
            c1 = (p1[0] + d * m1[0], p1[1] + d * m1[1])
            c2 = (p2[0] - d * m2[0], p2[1] - d * m2[1])
            out.append(f"C {c1[0]:.1f},{c1[1]:.0f} {c2[0]:.1f},{c2[1]:.0f} {p2[0]:.1f},{p2[1]:.0f}")
        return " ".join(out)

    def edge_path(pts: list[tuple[float, float]]) -> str:
        # Catmull-Rom for the two curling tails, horizontal-tangent for the body
        # in between. The pieces share endpoints, and the drift eases to vertical
        # at the seams, so they join smoothly. Assumes current point is pts[0].
        return " ".join((
            cr_segs(pts[:body_start + 1]),
            ht_segs(pts[body_start:body_end + 1]),
            cr_segs(pts[body_end:]),
        ))

    bands: list[str] = []
    for t in order:
        rp = list(zip(right[t], ys))             # top → bottom (right edge)
        lp = list(zip(left[t], ys))[::-1]        # bottom → top (left edge)
        # Symmetric tails put the body at the same index range in rp and lp.
        color = "var(--grey-soft)" if t == UNTAGGED else topic_color(t)
        d_attr = (
            f"M {rp[0][0]:.1f},{rp[0][1]:.0f} {edge_path(rp)} "
            f"L {lp[0][0]:.1f},{lp[0][1]:.0f} {edge_path(lp)} Z"
        )
        bands.append(f'<path d="{d_attr}" style="fill:{color}"/>')

    # Vertical fade: opaque across the entry body, dissolving to transparent
    # along each tendril toward its off-viewport tip.
    span = bot_tip - top_tip
    a = (first_y - top_tip) / span
    b = (last_y - top_tip) / span
    defs = (
        f'          <defs>\n'
        f'            <linearGradient id="ts-fade" x1="0" y1="{top_tip:.1f}" x2="0" y2="{bot_tip:.1f}" gradientUnits="userSpaceOnUse">\n'
        f'              <stop offset="0" stop-color="#000"/>\n'
        f'              <stop offset="{a:.3f}" stop-color="#fff"/>\n'
        f'              <stop offset="{b:.3f}" stop-color="#fff"/>\n'
        f'              <stop offset="1" stop-color="#000"/>\n'
        f'            </linearGradient>\n'
        f'            <mask id="ts-mask">\n'
        f'              <rect x="-300" y="{top_tip:.1f}" width="600" height="{span:.1f}" fill="url(#ts-fade)"/>\n'
        f'            </mask>\n'
        f'          </defs>\n'
    )
    return (
        f'<div class="topic-stream" style="height:{stage_height}px;" aria-label="Topics over time.">\n'
        f'        <div class="col-head" style="left:0;">topics</div>\n'
        f'        <svg viewBox="0 0 100 {stage_height}" preserveAspectRatio="none">\n'
        + defs
        + '          <g mask="url(#ts-mask)">\n'
        + "".join(f"            {b}\n" for b in bands)
        + '          </g>\n'
        '        </svg>\n'
        '      </div>'
    )


# ──────────────────────── archive ────────────────────────


def render_archive_year_groups(docs: list[Doc], topics_with_pages: set[str], root: str) -> str:
    entries = stream_entries(docs)
    if not entries:
        return EMPTY_NOTE.format("No entries yet.")

    # Group by year, then by month
    by_year: dict[int, dict[int, list[Doc]]] = {}
    for d in entries:
        by_year.setdefault(d.date.year, {}).setdefault(d.date.month, []).append(d)

    parts: list[str] = []
    for year in sorted(by_year, reverse=True):
        parts.append(f'<div class="year-sep">{year}</div>')
        for month in sorted(by_year[year], reverse=True):
            month_entries = by_year[year][month]
            month_name = datetime(year, month, 1).strftime("%B")
            count = len(month_entries)
            count_label = f"{count} entries" if count != 1 else "1 entry"
            rows = [
                render_entry_row(
                    d,
                    root,
                    f'<span class="topics">{render_topics_inline(d.tags, topics_with_pages, root)}</span>',
                    date_fmt="%d %b",
                )
                for d in month_entries
            ]
            parts.append(
                '<div class="month-group">\n'
                f'  <div class="month-head"><span class="name">{month_name}</span>'
                f'<span class="count">{count_label}</span></div>\n'
                f'{render_entry_list(rows, "entries")}\n'
                '</div>'
            )

    return "\n".join(parts)


# ──────────────────────── post: ctx strip & prev/next ────────────────────────


def render_ctx_strip(post: Doc, docs: list[Doc]) -> str:
    entries = stream_entries(docs)
    if not entries:
        return ""
    oldest, newest = entries[-1].date, entries[0].date
    span = max((newest - oldest).total_seconds(), 1.0)

    def pct(d: datetime) -> float:
        return (d - oldest).total_seconds() / span * 100.0

    # Months: walk start-of-month from oldest to newest. Drop labels
    # whose 1st-of-month lies before the oldest entry or after the
    # newest — they would render outside the strip's [0, 100]% range.
    mo_marks: list[tuple[float, str]] = []
    cursor = datetime(oldest.year, oldest.month, 1)
    end = datetime(newest.year, newest.month, 1)
    while cursor <= end:
        p = pct(cursor)
        if 0 <= p <= 100:
            mo_marks.append((p, cursor.strftime("%b").upper()))
        cursor = next_month(cursor)

    parts: list[str] = []
    parts.append(
        '<div class="ctx" aria-label="Position of this post in the stream timeline">'
    )
    parts.append('  <div class="baseline">')
    for p, lbl in mo_marks:
        parts.append(f'    <span class="mo" style="left:{p:.1f}%;">{lbl}</span>')
    for p in (0.0, 25.0, 50.0, 75.0, 100.0):
        parts.append(f'    <span class="tick" style="left:{p}%;"></span>')
    for d in entries:
        kind = d.kind or "note"
        is_here = d.src == post.src
        pos = pct(d.date)
        klass = "e here" if is_here else "e"
        # Re-anchor the "you are here" label when the dot sits near an
        # edge so the ::after text extends inward instead of overhanging.
        if is_here:
            if pos <= 10:
                klass += " edge-left"
            elif pos >= 90:
                klass += " edge-right"
        parts.append(
            f'    <span class="{klass}" data-kind="{kind}" style="left:{pos:.1f}%;"></span>'
        )
    parts.append('  </div>')
    parts.append('</div>')
    return "\n      ".join(parts)


def render_prev_next(post: Doc, docs: list[Doc], root: str) -> tuple[str, str]:
    entries = stream_entries(docs)
    try:
        i = next(idx for idx, d in enumerate(entries) if d.src == post.src)
    except StopIteration:
        return "", ""
    newer = entries[i - 1] if i > 0 else None
    older = entries[i + 1] if i + 1 < len(entries) else None

    def block(d: Doc | None, role: str) -> str:
        if not d:
            return f'<span class="{role}"></span>'
        when = d.date.strftime("%d %b %Y")
        kind = d.kind_name
        arrow = "← previous" if role == "prev" else "next →"
        title = entry_title(d)
        href = linkify(root, d.url_path.lstrip("/"))
        return (
            f'<a class="{role}" href="{href}">\n'
            f'          <div class="label">{arrow} · {kind}</div>\n'
            f'          <div class="when">{when}</div>\n'
            f'          <div class="ttl">{title}</div>\n'
            f'        </a>'
        )

    return block(older, "prev"), block(newer, "next")


# ──────────────────────── topic computed regions ────────────────────────


def render_topic_bars(topic_slug: str, entries: list[Doc], today: datetime) -> str:
    today = datetime(today.year, today.month, 1)
    months: list[tuple[int, int]] = []
    cursor = today
    for _ in range(12):
        months.append((cursor.year, cursor.month))
        cursor = prev_month(cursor)
    months.reverse()  # oldest first

    counts = []
    for y, m in months:
        c = sum(1 for d in entries if d.date and d.date.year == y and d.date.month == m and topic_slug in d.tags)
        counts.append(c)
    cmax = max(counts) if counts and max(counts) > 0 else 1

    bar_html = []
    for c in counts:
        h = round(c / cmax * 100) if cmax else 0
        bar_html.append(f'        <div class="bar" style="height:{h}%"></div>')
    scale_html = []
    for y, m in months:
        letter = datetime(y, m, 1).strftime("%b")[0]
        scale_html.append(f'        <span>{letter}</span>')

    return (
        '<div class="topic-bars" aria-label="Monthly count of entries on this topic, last 12 months">\n'
        '      <div class="axis">\n'
        + "\n".join(bar_html) + "\n"
        '      </div>\n'
        '      <div class="scale" aria-hidden="true">\n'
        + "\n".join(scale_html) + "\n"
        '      </div>\n'
        '    </div>'
    )


def render_cooc(topic_slug: str, entries: list[Doc], topics_with_pages: set[str], root: str) -> str:
    counts: dict[str, int] = {}
    for d in entries:
        if topic_slug not in d.tags:
            continue
        for t in d.tags:
            if t == topic_slug:
                continue
            counts[t] = counts.get(t, 0) + 1
    if not counts:
        return '<div class="cooc"></div>'
    items = sorted(counts.items(), key=lambda kv: -kv[1])
    parts = []
    for tag, c in items:
        url = topic_url(tag, topics_with_pages, root)
        anchor = f'<a href="{url}">{html.escape(tag)}</a>' if url else html.escape(tag)
        parts.append(f'<span class="pair">{anchor}<small>{c}</small></span>')
    return '<div class="cooc">' + "".join(parts) + '</div>'


def render_topic_entries(topic_slug: str, entries: list[Doc], root: str) -> str:
    matches = [d for d in entries if topic_slug in d.tags]
    if not matches:
        return EMPTY_NOTE.format("No entries yet.")
    return render_entry_list(
        [render_entry_row(d, root, kind_label(d)) for d in matches], "entries"
    )


# ──────────────────────── project related ────────────────────────


def render_related_entries(project: Doc, docs: list[Doc], root: str) -> str:
    """Posts/projects sharing at least one tag with this project, excluding self."""
    project_tags = set(project.tags)
    matches = [
        d for d in stream_entries(docs)
        if d.src != project.src and set(d.tags) & project_tags
    ]
    if not matches:
        return EMPTY_NOTE.format("No related entries.")
    return render_entry_list(
        [render_entry_row(d, root, kind_label(d)) for d in matches], "related"
    )


# ──────────────────────── project updates log & snapshot banner ────────────────────────


def _project_timeline_rows(project: Doc, docs: list[Doc]) -> list[Doc]:
    """All docs that belong on this project's timeline: every snapshot
    of the project itself (including the flat doc if the project is a
    flat single-version project) plus every post with project_link
    matching this project's slug. Returned in ascending date order so
    the rolling-status walk works."""
    rows: list[Doc] = []
    for d in docs:
        if d.type == "project" and d.slug == project.slug or d.type == "post" and d.project_link == project.slug:
            rows.append(d)
    rows.sort(key=lambda d: d.date or datetime.min)
    return rows


def _rolling_status(rows: list[Doc], project: Doc) -> dict[Path, tuple[str, bool]]:
    """Compute the project's effective status at each row's date.

    Returns a mapping src → (status_at_time, changed_by_this_row).
    `changed_by_this_row` is True when the row itself caused the change
    (either a project snapshot whose `status:` differs from the running
    state, or a post with `project_status_change`).
    """
    out: dict[Path, tuple[str, bool]] = {}
    status = (rows[0].status if rows and rows[0].type == "project" else None) or "ongoing"
    for d in rows:
        changed = False
        if d.type == "project" and d.status and d.status != status:
            status = d.status
            changed = True
        elif d.type == "post" and d.project_status_change and d.project_status_change != status:
            status = d.project_status_change
            changed = True
        out[d.src] = (status, changed)
    return out


def render_snapshot_banner(project: Doc, docs: list[Doc], root: str) -> str:
    """For non-canonical (older-version) snapshot pages, render a banner
    pointing the reader to the latest snapshot. Returns empty string for
    canonical pages (flat projects + latest snapshots)."""
    if project.is_canonical:
        return ""
    # Find the latest snapshot of the same slug.
    siblings = [d for d in docs if d.type == "project" and d.slug == project.slug]
    if not siblings:
        return ""
    latest = max(siblings, key=lambda d: d.date or datetime.min)
    when = project.date.strftime("%d %b %Y") if project.date else ""
    latest_href = linkify(root, latest.url_path.lstrip("/"))
    latest_when = latest.date.strftime("%d %b %Y") if latest.date else "latest"
    return (
        '<div class="snapshot-banner">'
        f'viewing snapshot from <strong>{html.escape(when)}</strong> · '
        f'<a href="{latest_href}">view latest ({html.escape(latest_when)})</a>'
        '</div>'
    )


def render_updates_log(project: Doc, docs: list[Doc], root: str) -> str:
    """Per-project chronology of snapshots + posts that reference this
    project: date, title link, and the kind — or, when the row changed
    the project's status, the new status.

    Renders descending. On a non-canonical snapshot page, the log is
    truncated to rows at-or-before the snapshot's date (so historical
    pages show the state as known at that time).
    """
    rows = _project_timeline_rows(project, docs)
    # A flat project with no linked posts has only itself in `rows`.
    # That's not interesting to show; readers see the canonical page.
    if project.is_canonical and all(d.src == project.src for d in rows):
        return EMPTY_NOTE.format("No updates yet.")

    statuses = _rolling_status(rows, project)

    # Truncate for non-canonical snapshot pages.
    cutoff = project.date if not project.is_canonical else None
    visible = [d for d in rows if cutoff is None or (d.date and d.date <= cutoff)]
    if not visible:
        return EMPTY_NOTE.format("No updates yet.")
    visible.sort(key=lambda d: d.date or datetime.min, reverse=True)

    def trailer(d: Doc) -> str:
        status_at, changed = statuses[d.src]
        if changed:
            return f'<span class="kind-lbl">→ {html.escape(status_at)}</span>'
        return kind_label(d)

    return render_entry_list(
        [render_entry_row(d, root, trailer(d), link=d.src != project.src) for d in visible],
        "related",
    )


# ──────────────────────── footer ────────────────────────
#
# Every page ends with the same line: when the site last changed, a strip
# of up to five size changes (one per changing build), and the total size
# of the generated site in bytes — a total that includes the footers.


@dataclass(frozen=True)
class FooterState:
    date_utc: str
    changes: tuple[Change, ...]
    total: int
    digest: str  # fingerprint of everything but the footers; see site_digest

    def after(self, date_utc: str, total: int, digest: str) -> FooterState:
        """The state after a build that brought the site to `total` bytes."""
        changes = (*self.changes, classify(total - self.total))[-5:]
        return FooterState(date_utc, changes, total, digest)


NO_FOOTER_STATE = FooterState("", (), 0, "")


def parse_change_value(s: str) -> int:
    sign, digits = s[0], s[1:]
    return {"+": 1, "-": -1, "=": 0}[sign] * int(digits)


def classify(delta: int) -> Change:
    delta = max(-999_999, min(999_999, delta))
    if delta > 0:
        return ("content_added", delta)
    if delta < 0:
        return ("content_removed", delta)
    return ("content_changed", 0)


def format_change(c: Change) -> str:
    # All three forms have the same byte length, so the footer's length
    # depends only on the number of changes and the digits of the total.
    klass, value = c
    if klass == "content_added":
        return f'<data class="{klass} content  " value="+{value:06d}">┴</data>'
    if klass == "content_removed":
        return f'<data class="{klass} content" value="-{-value:06d}">┬</data>'
    return f'<data class="{klass} content" value="=000000">─</data>'


def render_footer(state: FooterState) -> bytes:
    changes_html = "".join(format_change(c) for c in state.changes)
    sep = " " if state.changes else ""
    return (
        f'<p data-digest="{state.digest}">This website was modified on '
        f'<time class="content_modification_date" datetime="{state.date_utc}">{state.date_utc}</time>'
        f' and its size is {changes_html}{sep}'
        f'<data class="content_size" value="{state.total:08d}">{state.total} bytes</data>.</p>'
    ).encode()


def read_footer_state(landing_htm: Path) -> FooterState | None:
    """The footer the last build wrote, or None if there is none to read."""
    try:
        text = landing_htm.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    date, size = FOOTER_DATE_RE.search(text), CONTENT_SIZE_RE.search(text)
    if not date or not size:
        return None
    changes = tuple((klass, parse_change_value(val)) for klass, val in CHANGE_RE.findall(text))
    digest = CONTENT_DIGEST_RE.search(text)
    return FooterState(
        date.group(1), changes[-5:], int(size.group(1)), digest.group(1) if digest else ""
    )


def solve_footer(
    prev: FooterState, date_utc: str, digest: str, fixed_bytes: int, copies: int
) -> FooterState:
    """The footer state whose total counts itself: `fixed_bytes` of
    everything else plus `copies` footers.

    The footer's length depends on the total only through its number of
    digits, so try each digit count and keep the one that is consistent."""
    for digits in range(1, 9):
        guess = prev.after(date_utc, 10 ** (digits - 1), digest)
        total = fixed_bytes + copies * len(render_footer(guess))
        state = prev.after(date_utc, total, digest)
        if fixed_bytes + copies * len(render_footer(state)) == total:
            return state
    sys.exit("site too large for the footer's 8-digit byte counter")


# ──────────────────────── per-doc variable assembly ────────────────────────


def build_vars_for(
    doc: Doc, docs: list[Doc], topics_with_pages: set[str], today: datetime
) -> dict[str, str]:
    """Placeholder values for a doc's own template and the page head."""
    root = root_prefix(doc.url_path)
    nav = render_nav(doc.url_path, docs, root)
    vars: dict[str, str] = {
        "title": html.escape(doc.title),
        "description": html.escape(doc.summary or doc.title),
        "canonical": doc.canonical,
        "og_type": doc.og_type,
        "nav": nav,
        "root": root,
    }

    if doc.type == "landing":
        vars["stream_timeline"] = render_stream_timeline(docs, today)

    elif doc.type == "page":
        vars["body_grid"] = split_body_into_sections(doc.body_html, doc.h2_label, doc.h2_slug)

    elif doc.type == "post":
        vars["ctx_strip"] = render_ctx_strip(doc, docs)
        vars["kind"] = doc.kind_name
        vars["date_iso"] = doc.date_iso
        vars["date_human"] = doc.date_human
        vars["read_minutes"] = (
            f"\n          <span>·</span>\n          <span>~{doc.read_minutes} min</span>"
            if doc.read_minutes
            else ""
        )
        vars["topics"] = render_topics_inline(doc.tags, topics_with_pages, root)
        vars["title_html"] = html.escape(doc.title)
        vars["body"] = doc.body_html
        prev_b, next_b = render_prev_next(doc, docs, root)
        vars["prev_block"] = prev_b
        vars["next_block"] = next_b

    elif doc.type == "archive":
        entries = stream_entries(docs)
        vars["entry_count"] = f"{len(entries)} entries" if len(entries) != 1 else "1 entry"
        if entries:
            oldest = entries[-1].date.strftime("%b %Y")
            newest = entries[0].date.strftime("%b %Y")
            vars["date_range"] = f"{oldest} – {newest}" if oldest != newest else newest
        else:
            vars["date_range"] = "—"
        vars["year_groups"] = render_archive_year_groups(docs, topics_with_pages, root)

    elif doc.type == "topic":
        entries = stream_entries(docs)
        matches = [d for d in entries if doc.slug in d.tags]
        vars["topic_color_var"] = topic_color(doc.slug)
        vars["topic_name"] = html.escape(doc.slug)
        vars["entry_count"] = str(len(matches))
        share = (len(matches) / len(entries) * 100) if entries else 0
        vars["share_pct"] = f"{share:.0f}%"
        vars["topic_bars"] = render_topic_bars(doc.slug, entries, today)
        vars["cooc_chips"] = render_cooc(doc.slug, entries, topics_with_pages, root)
        vars["body"] = doc.body_html
        vars["topic_entries"] = render_topic_entries(doc.slug, entries, root)

    elif doc.type == "project":
        badge_cls = "badge archived" if doc.status == "archived" else "badge"
        status_label = html.escape(doc.status or "ongoing")
        vars["status_badge"] = f'<span class="{badge_cls}"><i></i>{status_label}</span>'
        started = doc.date.strftime("%d %b %Y") if doc.date else ""
        vars["status_meta"] = (
            f'<span><span class="k">started</span> <span class="v">{started}</span></span>'
        )
        vars["title_html"] = html.escape(doc.title)
        vars["topics"] = render_topics_inline(doc.tags, topics_with_pages, root)
        vars["body"] = doc.body_html
        vars["related_entries"] = render_related_entries(doc, docs, root)
        vars["ctx_strip"] = render_ctx_strip(doc, docs)
        prev_b, next_b = render_prev_next(doc, docs, root)
        vars["prev_block"] = prev_b
        vars["next_block"] = next_b
        vars["snapshot_banner"] = render_snapshot_banner(doc, docs, root)
        vars["updates_log"] = render_updates_log(doc, docs, root)

    return vars


# ──────────────────────── templates ────────────────────────


def fill(template: str, values: dict[str, str], name: str) -> str:
    """Substitute every {{key}} in `template` in a single pass, so braces
    inside substituted values (i.e. in authored content) are left alone."""
    def value(m: re.Match[str]) -> str:
        if m.group(1) not in values:
            sys.exit(f"{name}: unknown placeholder {m.group(0)}")
        return values[m.group(1)]
    return VAR_RE.sub(value, template)


def load_templates(templates_dir: Path) -> dict[str, str]:
    templates = {
        p.stem: p.read_text(encoding="utf-8") for p in sorted(templates_dir.glob("*.template"))
    }
    required = {"base", "landing", "page", "post", "topic", "project", "archive"}
    if missing := required - set(templates):
        sys.exit(f"missing templates: {sorted(missing)}")
    if templates["base"].count(FOOTER_SLOT) != 1:
        sys.exit(f"base.template must contain {FOOTER_SLOT} exactly once")
    return templates


@dataclass
class Page:
    """A rendered page, split around the footer slot."""
    paths: list[Path]
    before: bytes
    after: bytes

    def with_footer(self, footer: bytes) -> bytes:
        return self.before + footer + self.after


def render_page(doc: Doc, values: dict[str, str], templates: dict[str, str]) -> Page:
    """Fill the doc's own template, then the base layout around it."""
    values = {**values, "type": doc.type}
    values["content"] = fill(templates[doc.type], values, f"{doc.type}.template").rstrip("\n")
    before, after = (
        minify_html(fill(part, values, "base.template")).encode("utf-8")
        for part in templates["base"].split(FOOTER_SLOT)
    )
    return Page([doc.out_path, *doc.extra_out_paths], before, after)


# ──────────────────────── output tree ────────────────────────

CSS_SOURCES = ("reset.css", "default.css", "site.css")


def collect_assets(assets_dir: Path) -> dict[Path, bytes]:
    """The static files the site should hold, keyed by site-relative path.

    assets/ is mirrored verbatim with one exception: the three CSS
    sources are concatenated in cascade order and minified into a single
    `style.css`. Templates link only `style.css`."""
    if not assets_dir.is_dir():
        sys.exit(f"missing assets dir: {assets_dir}")
    css_paths = [assets_dir / name for name in CSS_SOURCES]
    out: dict[Path, bytes] = {}
    for src in sorted(assets_dir.rglob("*")):
        if src.is_dir() or src in css_paths:
            continue
        out[src.relative_to(assets_dir)] = src.read_bytes()
    combined = "\n".join(p.read_text(encoding="utf-8") for p in css_paths if p.exists())
    out[Path("style.css")] = minify_css(combined).encode("utf-8")
    return out


def reference_date(docs: list[Doc]) -> datetime:
    """The day the time-based charts are anchored to: the newest entry's
    date. Anchoring to the content rather than the wall clock keeps the
    newest entry at the top of the stream however long ago it was
    written, and makes the output a pure function of the sources."""
    entries = stream_entries(docs)
    d = entries[0].date if entries else datetime.now(UTC)
    return datetime(d.year, d.month, d.day)


def site_digest(site: dict[Path, bytes], out_dir: Path) -> str:
    """Fingerprint of a site rendered with empty footers. Two builds with
    the same digest differ at most in their footers."""
    h = hashlib.sha256()
    for f in sorted(site):
        h.update(f.relative_to(out_dir).as_posix().encode("utf-8") + b"\0")
        h.update(len(site[f]).to_bytes(8, "big") + site[f])
    return h.hexdigest()[:16]


def unexpected_files(out_dir: Path, wanted: dict[Path, bytes]) -> tuple[list[Path], list[Path]]:
    """Files in the output dir the build would not write, as (stale, stray).

    Stale files are pages of content that no longer exists — any
    `index.htm` is the build's own — and get deleted. Stray files are
    anything else; the build leaves them alone and does not count them."""
    if not out_dir.is_dir():
        return [], []
    extra = sorted(f for f in out_dir.rglob("*") if f.is_file() and f not in wanted)
    stale = [f for f in extra if f.name == "index.htm"]
    return stale, [f for f in extra if f.name != "index.htm"]


def is_up_to_date(wanted: dict[Path, bytes]) -> bool:
    return all(f.is_file() and f.read_bytes() == data for f, data in wanted.items())


def write_site(out_dir: Path, wanted: dict[Path, bytes], stale: list[Path]) -> None:
    for f in stale:
        f.unlink()
        # Drop the directories the page leaves empty.
        for parent in f.relative_to(out_dir).parents[:-1]:
            try:
                (out_dir / parent).rmdir()
            except OSError:
                break
    for f, data in wanted.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)


# ──────────────────────── orchestrator ────────────────────────


def main(argv: list[str] | None = None, root: Path = ROOT, now: datetime | None = None) -> int:
    """Build `root`/docs from `root`/{content,templates,assets}.

    `now` is the timestamp stamped into the footer when the output
    changes (defaults to the current UTC time). The footer of the
    previous build — `root`/docs/index.htm, if present — is carried over
    when the site is otherwise unchanged, so the timestamp and size
    history only move when the site does.

    `--debug` builds a copy with layout outlines into `root`/docs-debug."""
    argv = sys.argv[1:] if argv is None else argv
    debug = "--debug" in argv
    out_dir = root / ("docs-debug" if debug else "docs")

    docs = load_docs(root / "content", out_dir)
    for d in docs:
        d.body_html = render_markdown(d.body_md)
    docs.append(make_archive_doc(out_dir))
    landings = [d for d in docs if d.type == "landing"]
    if len(landings) != 1:
        sys.exit(f"expected exactly 1 landing doc, got {len(landings)}")

    today = reference_date(docs)
    # Topic slugs that have a page (used to decide whether to link or just style)
    topics_with_pages = {d.slug for d in docs if d.type == "topic"}
    # A site-wide gutter width, so every page's <main> has the same outer
    # width regardless of which H2 label it carries.
    head_extra = f'  <style id="gutter-pin">:root{{--gutter:{compute_gutter_ch(docs)}ch;}}</style>\n'
    if debug:
        head_extra += DEBUG_STYLES

    templates = load_templates(root / "templates")
    pages = [
        render_page(
            d,
            {**build_vars_for(d, docs, topics_with_pages, today), "head_extra": head_extra},
            templates,
        )
        for d in docs
    ]
    assets = {out_dir / rel: data for rel, data in collect_assets(root / "assets").items()}

    def site_with(footer: bytes) -> dict[Path, bytes]:
        site = dict(assets)
        for page in pages:
            site.update(dict.fromkeys(page.paths, page.with_footer(footer)))
        return site

    def total_bytes(site: dict[Path, bytes]) -> int:
        return sum(len(data) for data in site.values())

    # The previous footer is the build's state. If the site is otherwise
    # the same as the one that footer was written for, keep it — timestamp
    # and size history only move when the site does.
    bare = site_with(b"")
    digest = site_digest(bare, out_dir)
    n_files = sum(len(page.paths) for page in pages)
    prev = read_footer_state(out_dir / "index.htm")
    state = prev
    if prev is None or prev.digest != digest:
        state = solve_footer(
            prev or NO_FOOTER_STATE,
            (now or datetime.now(UTC)).strftime("%Y-%m-%d %H:%M"),
            digest,
            fixed_bytes=total_bytes(bare),
            copies=n_files,
        )
    site = site_with(render_footer(state))
    if total_bytes(site) != state.total:
        sys.exit(f"footer declares {state.total} bytes, site has {total_bytes(site)}")

    stale, stray = unexpected_files(out_dir, site)
    _warn_about(stray, root)
    summary = f"{len(pages)} page(s); total {state.total} bytes"
    if not stale and is_up_to_date(site):
        print(f"up to date; {summary}")
        return 0
    write_site(out_dir, site, stale)
    target = f" into {out_dir.name}/" if debug else ""
    if state is prev:
        print(f"rebuilt{target}, content unchanged; {summary}")
    else:
        delta = state.total - (prev.total if prev else 0)
        print(f"built{target}; {summary}; delta {delta:+d}")
    return 0


def _warn_about(stray: list[Path], root: Path) -> None:
    for f in stray:
        print(f"warning: {f.relative_to(root)} is not part of the build "
              f"(put static files in assets/)", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
