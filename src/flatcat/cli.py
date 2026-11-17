"""flatcat -- flatten one git commit into a single context document."""

from __future__ import annotations

import argparse
import os
import sys

from .git import (
    BlobReader, GitError, commit_metadata, is_binary, list_tree, toplevel,
)
from .ignore import IGNORE_FILE, IgnoreRules
from .render import render_document

DEFAULT_MAX_BYTES = 200_000


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="flatcat",
        description="Flatten one git commit into a single context document.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Files matched by .flatcatignore at the repository root are left out.",
    )
    parser.add_argument("-C", "--repo", default=".",
                        help="a path inside the repository (default: .)")
    parser.add_argument("-r", "--ref", default="HEAD",
                        help="the commit-ish to render (default: HEAD)")
    parser.add_argument("-o", "--out", default="-",
                        help="output file, '-' for stdout (default: -)")
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES,
                        help=f"budget for inlined file bodies (default: {DEFAULT_MAX_BYTES})")
    parser.add_argument("--tree-only", action="store_true",
                        help="structure only, no file contents")
    parser.add_argument("--no-line-numbers", action="store_true",
                        help="for reading by eye, not for a model")
    parser.add_argument("--no-ignore", action="store_true",
                        help=f"do not read {IGNORE_FILE}")
    parser.add_argument("--ignore-file", default=None,
                        help=f"use another ignore file (default: <repo>/{IGNORE_FILE})")
    parser.add_argument("--list-filtered", action="store_true",
                        help="also name the paths the filter dropped")
    return parser.parse_args(argv)


def collect(repo: str, entries: list[dict], *, tree_only: bool,
            max_bytes: int) -> tuple[list[tuple[dict, bytes]], list[tuple[dict, str]]]:
    """Read the bodies that fit, and record a reason for every one that does not."""
    inline: list[tuple[dict, bytes]] = []
    skipped: list[tuple[dict, str]] = []
    budget = max_bytes
    reader = BlobReader(repo)
    try:
        for entry in entries:
            if entry["mode"] == "160000":
                skipped.append((entry, "submodule pointer -- contents live elsewhere"))
            elif tree_only:
                skipped.append((entry, "tree-only run"))
            elif entry["mode"] == "120000":
                inline.append((entry, reader.read(entry["sha"]) or b""))
            elif entry["size"] > budget:
                skipped.append((entry, f"{entry['size']} bytes, budget left {budget}"))
            else:
                data = reader.read(entry["sha"]) or b""
                if is_binary(data):
                    skipped.append((entry, "binary"))
                else:
                    inline.append((entry, data))
                    budget -= len(data)
    finally:
        reader.close()
    return inline, skipped


def apply_ignore(repo: str, entries: list[dict], args) -> tuple[list[dict], list[dict], str]:
    """Filter `entries`, and describe in one phrase what did the filtering."""
    if args.no_ignore:
        return entries, [], "--no-ignore"
    path = args.ignore_file or os.path.join(toplevel(repo), IGNORE_FILE)
    rules = IgnoreRules.load(path)
    if rules is None:
        return entries, [], f"no {IGNORE_FILE} found"
    if not rules:
        return entries, [], f"{os.path.basename(path)} (no patterns)"
    kept, dropped = rules.partition(entries)
    return kept, dropped, f"{os.path.basename(path)} ({len(rules)} patterns)"


def run(args) -> int:
    meta = commit_metadata(args.repo, args.ref)
    entries = list_tree(args.repo, meta["commit"])
    entries, filtered, ignore_note = apply_ignore(args.repo, entries, args)
    inline, skipped = collect(args.repo, entries,
                              tree_only=args.tree_only, max_bytes=args.max_bytes)

    document = render_document(
        repo_name=os.path.basename(os.path.abspath(toplevel(args.repo))),
        meta=meta,
        paths=[entry["path"] for entry in entries],
        inline=inline,
        skipped=skipped,
        filtered=filtered,
        ignore_note=ignore_note,
        tree_only=args.tree_only,
        line_numbers=not args.no_line_numbers,
        list_filtered=args.list_filtered,
    )

    if args.out == "-":
        sys.stdout.write(document)
    else:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(document)
        print(f"{args.out}: {len(document)} bytes, {len(document.splitlines())} lines",
              file=sys.stderr)
    return 0


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        return run(args)
    except GitError as exc:
        print(f"flatcat: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
