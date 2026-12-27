"""Tests for build.py. Run with `pytest` from the repository root."""
from __future__ import annotations

import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import build  # noqa: E402


# ──────────────────────── helpers ────────────────────────


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def md(title: str = "T", summary: str = "S", **extra: str) -> str:
    lines = [f'title: "{title}"', f'summary: "{summary}"']
    lines += [f"{k}: {v}" for k, v in extra.items()]
    return "---\n" + "\n".join(lines) + "\n---\n\nBody text.\n"


@pytest.fixture
def site(tmp_path: Path) -> Path:
    """A minimal site root using the real templates and assets."""
    shutil.copytree(REPO / "templates", tmp_path / "templates")
    shutil.copytree(REPO / "assets", tmp_path / "assets")
    content = tmp_path / "content"
    write(content / "index.md", '---\ntitle: "home"\n---\n')
    write(content / "about.md", '---\ntitle: "about"\nnav_label: about\n---\n\nHello.\n')
    write(content / "topics" / "method.md", '---\ntitle: "method"\n---\n\nAbout method.\n')
    write(content / "posts" / "2020-01-10-first.md", md("First", tags="[method]"))
    write(content / "posts" / "2020-03-05-1830-second.md", md("Second", tags="[method, other]"))
    write(content / "projects" / "atlas" / "2020-02-01.md", md("Atlas", status="ongoing"))
    write(content / "projects" / "atlas" / "2020-04-01.md", md("Atlas v2", status="archived"))
    return tmp_path


def load(root: Path) -> list[build.Doc]:
    return build.load_docs(root / "content", root / "docs")


def snapshot(docs_dir: Path) -> dict[Path, bytes]:
    return {f: f.read_bytes() for f in docs_dir.rglob("*") if f.is_file()}


T1 = datetime(2021, 1, 1, 12, 0, tzinfo=timezone.utc)
T2 = datetime(2022, 2, 2, 12, 0, tzinfo=timezone.utc)


# ──────────────────────── filename / layout parsing ────────────────────────


@pytest.mark.parametrize(
    "stem, expected",
    [
        ("2026-05-19-truncated-y-axes", (datetime(2026, 5, 19), "truncated-y-axes")),
        ("2026-05-19-2203-truncated", (datetime(2026, 5, 19, 22, 3), "truncated")),
        ("2026-05-27", (datetime(2026, 5, 27), None)),
        ("2026-05-27-0915", (datetime(2026, 5, 27, 9, 15), None)),
        ("2026-13-01-bad-month", (None, None)),
        ("2026-05-19-2503-bad-hour", (None, None)),
        ("no-date", (None, None)),
    ],
)
def test_parse_stem_datetime(stem, expected):
    assert build.parse_stem_datetime(stem) == expected


@pytest.mark.parametrize(
    "parts, expected",
    [
        (("index.md",), "landing"),
        (("about.md",), "page"),
        (("posts", "2020-01-01-x.md"), "post"),
        (("projects", "x", "2020-01-01.md"), "project"),
        (("topics", "x.md"), "topic"),
        (("misc", "x.md"), None),
        (("posts", "a", "b", "c.md"), None),
    ],
)
def test_derive_type(parts, expected):
    assert build.derive_type(parts) == expected


def test_frontmatter():
    meta, body = build.parse_frontmatter("---\ntitle: x\n---\nbody\n", Path("f.md"))
    assert meta == {"title": "x"} and body == "body\n"
    assert build.parse_frontmatter("no frontmatter", Path("f.md")) == ({}, "no frontmatter")
    with pytest.raises(SystemExit):
        build.parse_frontmatter("---\ntitle: x\n", Path("f.md"))


# ──────────────────────── loading ────────────────────────


def test_load_flat_post(site):
    docs = {d.slug: d for d in load(site) if d.type == "post"}
    assert set(docs) == {"first", "second"}
    assert docs["first"].date == datetime(2020, 1, 10)
    assert docs["second"].date == datetime(2020, 3, 5, 18, 30)
    assert docs["second"].url_path == "/posts/second/"
    assert docs["second"].tags == ["method", "other"]


def test_load_versioned_snapshots(site):
    snaps = sorted((d for d in load(site) if d.type == "project"), key=lambda d: d.date)
    old, new = snaps
    assert (old.is_canonical, new.is_canonical) == (False, True)
    assert (old.kind, new.kind) == ("project", "update")
    assert old.url_path == "/projects/atlas/2020-02-01/"
    # The latest snapshot is mirrored at the slug's canonical URL.
    assert new.extra_out_paths == [site / "docs" / "projects" / "atlas" / "index.htm"]


def test_drafts_are_skipped(site):
    write(site / "content" / "posts" / "2020-05-01-wip.md", md(draft="true"))
    assert "wip" not in {d.slug for d in load(site)}


@pytest.mark.parametrize(
    "rel, text",
    [
        ("posts/2020-05-01-x.md", '---\ntitle: "no summary"\n---\n'),
        ("posts/2020-05-01-x.md", '---\nsummary: "no title"\n---\n'),
        ("posts/undated.md", md()),
        ("posts/2020-05-01-x.md", md(kind="nonsense")),
        ("posts/2020-05-01-x.md", md(project="missing")),
        ("posts/2020-05-01-x.md", md(project_status="archived")),
        ("projects/2020-05-01-atlas.md", md()),  # clashes with projects/atlas/
        ("projects/atlas/2020-05-01-tail.md", md()),
        ("misc/x.md", md()),
    ],
)
def test_invalid_content_aborts(site, rel, text):
    write(site / "content" / rel, text)
    with pytest.raises(SystemExit):
        load(site)


# ──────────────────────── project status ────────────────────────


def test_rolling_status(site):
    write(
        site / "content" / "posts" / "2020-03-01-revive.md",
        md("Revive", project="atlas", project_status="paused"),
    )
    docs = load(site)
    project = next(d for d in docs if d.type == "project" and d.is_canonical)
    rows = build._project_timeline_rows(project, docs)
    assert [d.title for d in rows] == ["Atlas", "Revive", "Atlas v2"]
    statuses = build._rolling_status(rows, project)
    assert [statuses[d.src] for d in rows] == [
        ("ongoing", False),
        ("paused", True),
        ("archived", True),
    ]


# ──────────────────────── minifiers & footer ────────────────────────


def test_minify_html():
    src = "<div>\n  <p>a  <b>b</b> <i>c</i></p>\n  <!-- gone -->\n  <pre>  keep\n  this </pre>\n</div>"
    assert build.minify_html(src) == "<div><p>a <b>b</b> <i>c</i></p><pre>  keep\n  this </pre></div>"


def test_minify_css():
    src = "/* c */\na > b {\n  color: red;\n  margin: clamp(1rem, 2vw, 2rem);\n}\n"
    assert build.minify_css(src) == "a>b{color:red;margin:clamp(1rem,2vw,2rem)}"


@pytest.mark.parametrize("delta", [0, 1, -1, 123456, -5_000_000, 5_000_000])
def test_change_round_trip(delta):
    change = build.classify(delta)
    assert abs(change[1]) <= 999_999
    (klass, value), = build.CHANGE_RE.findall(build.format_change(change))
    assert (klass, build.parse_change_value(value)) == change


def test_root_prefix_and_linkify():
    assert build.root_prefix("/") == ""
    assert build.root_prefix("/posts/foo/") == "../../"
    assert build.linkify("", "") == "index.htm"
    assert build.linkify("../", "posts/foo/") == "../posts/foo/index.htm"
    assert build.linkify("../", "style.css") == "../style.css"


# ──────────────────────── end to end ────────────────────────


def test_build_writes_site_with_exact_size(site):
    assert build.main([], root=site, now=T1) == 0
    docs_dir = site / "docs"
    files = snapshot(docs_dir)
    for rel in ("index.htm", "about/index.htm", "archive/index.htm", "style.css",
                "posts/first/index.htm", "topics/method/index.htm",
                "projects/atlas/index.htm", "projects/atlas/2020-02-01/index.htm"):
        assert docs_dir / rel in files, rel
    landing = files[docs_dir / "index.htm"].decode()
    total = sum(len(b) for b in files.values())
    assert f'value="{total:08d}">{total} bytes' in landing
    assert "2021-01-01 12:00" in landing
    assert "{{" not in landing


def test_rebuild_without_changes_writes_nothing(site):
    build.main([], root=site, now=T1)
    before = snapshot(site / "docs")
    build.main([], root=site, now=T2)
    assert snapshot(site / "docs") == before


def test_rebuild_after_change_updates_footer_everywhere(site):
    build.main([], root=site, now=T1)
    write(site / "content" / "posts" / "2020-05-01-third.md", md("Third"))
    build.main([], root=site, now=T2)
    files = snapshot(site / "docs")
    assert site / "docs" / "posts" / "third" / "index.htm" in files
    pages = [b.decode() for f, b in files.items() if f.suffix == ".htm"]
    assert all("2022-02-02 12:00" in p for p in pages)
    assert all('class="content_added' in p for p in pages)


def test_removed_content_is_cleaned_up(site):
    build.main([], root=site, now=T1)
    (site / "content" / "posts" / "2020-01-10-first.md").unlink()
    build.main([], root=site, now=T2)
    assert not (site / "docs" / "posts" / "first").exists()


def test_stream_is_anchored_to_newest_entry(site):
    """The newest entry sits at the top of the stream no matter how long
    ago it was written (the fixture's entries are from 2020)."""
    build.main([], root=site, now=T1)
    landing = (site / "docs" / "index.htm").read_text(encoding="utf-8")
    first_article = landing[landing.index("<article"):]
    assert first_article.startswith(f'<article data-kind="update" style="top:{build.ENTRY_PAD_TOP}px;">')


def test_footer_size_is_corrected_when_docs_changed_underneath(site):
    """docs/ matching the sources is not enough to skip the build: the
    byte count declared in the footer must be right too."""
    build.main([], root=site, now=T1)
    for cname in (site / "assets" / "CNAME", site / "docs" / "CNAME"):
        cname.write_text("x.example\n", encoding="utf-8")
    build.main([], root=site, now=T2)
    files = snapshot(site / "docs")
    total = sum(len(b) for b in files.values())
    assert f"{total} bytes" in files[site / "docs" / "index.htm"].decode()
