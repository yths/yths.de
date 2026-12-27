# content kitchen sinks

One heavily commented markdown file per content type, exercising every
feature `build.py` supports. They are **not** part of the build: they live
outside `content/` and all carry `draft: true`.

To start a new entry, copy one into place and strip the comments and
`draft: true`:

| file | copy to |
| --- | --- |
| `landing.md` | `content/index.md` |
| `page.md` | `content/<slug>.md` |
| `post-note.md` | `content/posts/<YYYY-MM-DD>-<slug>.md` |
| `post-thought.md` | `content/posts/<YYYY-MM-DD>-<slug>.md` |
| `post-reading.md` | `content/posts/<YYYY-MM-DD>-<slug>.md` |
| `project.md` | `content/projects/<YYYY-MM-DD>-<slug>.md` |
| `topic.md` | `content/topics/<slug>.md` |

The authoring reference — content types, filename conventions, every
frontmatter key, tags, markdown features — is
[`content/help.md`](../content/help.md), published at `/help/`. It is the
only place those rules are written down; these files just show them in use.
