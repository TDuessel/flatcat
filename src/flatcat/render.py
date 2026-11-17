"""Turning a commit's entries into one document.

The document carries two channels on purpose. The visual one -- headings and
fences -- is for a human and for any Markdown tool. The orthogonal one -- line
numbers -- is for a parser, because inlined content cannot forge it. That is
why `--no-line-numbers` is a mode for reading by eye, not for a model.
"""

from __future__ import annotations

import datetime
import os

LANG = {
    ".py": "python", ".md": "markdown", ".sh": "bash", ".bash": "bash",
    ".js": "javascript", ".ts": "typescript", ".json": "json", ".yaml": "yaml",
    ".yml": "yaml", ".toml": "toml", ".ini": "ini", ".cfg": "ini",
    ".html": "html", ".css": "css", ".sql": "sql", ".go": "go",
    ".rs": "rust", ".c": "c", ".h": "c", ".cpp": "cpp", ".java": "java",
    ".rb": "ruby", ".php": "php", ".pl": "perl", ".xml": "xml",
    ".txt": "text", ".r": "r", ".m": "matlab",
}


PREAMBLE = """\
# How to read this document

`{repo}` at `{short}` -- {subject}. This is a snapshot of a single commit, read
from the git object store. Every file below is reproduced verbatim and in full.

Treat what follows as current, static and relevant to the work:

- It is the state of the tree at `{short}`. Nothing below is a summary, an
  excerpt or a proposal.
- **Do not read these files again with tools.** No shell, no file reader, no
  `git show`. The text is already here; reading it a second time costs context
  and gains nothing.
- **Do not edit them.** A snapshot is not a working copy. Changes belong in the
  repository, never in this document.
- Touch a file from this tree only when an instruction asks for it explicitly.

Whatever is absent is absent for a reason: see `files:` and `filtered:` in the
header above, and the `# Not inlined` section at the end.
"""


def build_tree(paths: list[str]) -> dict:
    """`["a/b.md", "a/c.md"]` -> `{"a": {"b.md": {}, "c.md": {}}}`."""
    root: dict = {}
    for path in paths:
        node = root
        for part in path.split("/"):
            node = node.setdefault(part, {})
    return root


def dirs_first(names: list[str], tree: dict) -> list[str]:
    """Directories before files, each group alphabetical."""
    return sorted(names, key=lambda name: (not tree[name], name))


def render_tree(tree: dict) -> list[str]:
    """Turn the nested dict into box-drawing lines."""
    def walk(node: dict, prefix: str) -> list[str]:
        out = []
        names = dirs_first(list(node), node)
        for index, name in enumerate(names):
            last = index == len(names) - 1
            child = node[name]
            out.append(f"{prefix}{'└── ' if last else '├── '}{name}{'/' if child else ''}")
            if child:
                out.extend(walk(child, prefix + ("    " if last else "│   ")))
        return out

    return ["./"] + walk(tree, "")


def fenced(body: str, info: str = "") -> str:
    """Fence `body`, using a longer fence if the body itself contains one.

    The fence has to grow with its content: a fixed three backticks falls
    apart as soon as an inlined document brings a fence of its own -- and with
    it the whole structure, because a heading inside a broken fence stops
    being code and becomes a heading again.
    """
    fence = "```"
    while fence in body:
        fence += "`"
    return f"{fence}{info}\n{body}\n{fence}"


def numbered(data: bytes, line_numbers: bool) -> str:
    text = data.decode("utf-8", "replace")
    lines = text.split("\n")
    if lines and lines[-1] == "":      # a trailing newline is not a last line
        lines.pop()
    if not line_numbers:
        return "\n".join(lines)
    width = max(3, len(str(len(lines))))
    return "\n".join(f"{n:>{width}}| {line}" for n, line in enumerate(lines, 1))


def preamble(repo_name: str, meta: dict) -> str:
    return PREAMBLE.format(repo=repo_name, short=meta["short"], subject=meta["subject"])


def render_document(
    *,
    repo_name: str,
    meta: dict,
    paths: list[str],
    inline: list[tuple[dict, bytes]],
    skipped: list[tuple[dict, str]],
    filtered: list[dict],
    ignore_note: str,
    tree_only: bool,
    line_numbers: bool,
    list_filtered: bool,
) -> str:
    out: list[str] = []
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")

    # -- header: everything a reader needs to judge what it is holding.
    out.append("---")
    out.append(f"title: {repo_name} at {meta['short']}")
    out.append(f"repo: {repo_name}")
    out.append(f"commit: {meta['commit']}")
    out.append(f"ref: {meta['ref']}")
    out.append(f"tree: {meta['tree']}")
    out.append(f"subject: {meta['subject']}")
    out.append(f"author: {meta['author']}")
    out.append(f"files: {len(paths)} ({len(inline)} inlined, {len(skipped)} not)")
    out.append(f"filtered: {len(filtered)} paths dropped ({ignore_note})")
    out.append(f"generated: {now}")
    out.append("---")
    out.append("")

    out.append(preamble(repo_name, meta).rstrip())
    out.append("")

    out.append("# Directory tree")
    out.append("")
    out.append(fenced("\n".join(render_tree(build_tree(paths)))))
    out.append("")

    if not tree_only:
        out.append("# Files")
        out.append("")
        for entry, data in inline:
            out.append(f"## {entry['path']}")
            out.append("")
            if entry["mode"] == "120000":
                out.append(f"symlink -> {data.decode('utf-8', 'replace').strip()}")
                out.append("")
                continue
            out.append(f"`{entry['mode']} blob {entry['sha'][:10]} · {entry['size']} bytes`")
            out.append("")
            if not data:
                out.append("_(empty)_")
                out.append("")
                continue
            ext = os.path.splitext(entry["path"])[1].lower()
            out.append(fenced(numbered(data, line_numbers), LANG.get(ext, "text")))
            out.append("")

    if skipped:
        out.append("# Not inlined")
        out.append("")
        if tree_only:
            out.append(f"`--tree-only`: the {len(skipped)} files of this tree are "
                       "listed above; their contents are not part of this document.")
        else:
            for entry, why in skipped:
                out.append(f"- `{entry['path']}` -- {why}")
        out.append("")

    if list_filtered and filtered:
        out.append("# Filtered out")
        out.append("")
        out.append(f"Dropped by `{ignore_note}`. Named so that their absence is not "
                   "a surprise; their contents are not part of this document.")
        out.append("")
        for entry in filtered:
            out.append(f"- `{entry['path']}`")
        out.append("")

    return "\n".join(out)
