"""Reading a commit: the object store, never the working tree.

Everything a document is built from comes through `git ls-tree` and
`git cat-file`. That is what makes the output reproducible: it does not matter
what is checked out, whether anything is dirty, or whether the commit is
checked out at all.
"""

from __future__ import annotations

import subprocess

# git's own heuristic: a NUL byte within the first 8000 bytes means binary.
BINARY_SNIFF_BYTES = 8000


class GitError(RuntimeError):
    """A git invocation flatcat depends on did not succeed."""


def git(repo: str, *args: str) -> bytes:
    """Run a git command against `repo` and return raw stdout."""
    proc = subprocess.run(
        ["git", "-C", repo, *args],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if proc.returncode != 0:
        raise GitError(
            f"git {' '.join(args)} failed:\n"
            f"{proc.stderr.decode('utf-8', 'replace').strip()}"
        )
    return proc.stdout


class BlobReader:
    """Read blobs one at a time from a single `git cat-file --batch` process.

    One process for a whole run keeps a large repository fast; the write/read
    pairing per blob guarantees the pipes never fill up and deadlock.
    """

    def __init__(self, repo: str) -> None:
        self._proc = subprocess.Popen(
            ["git", "-C", repo, "cat-file", "--batch"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        )

    def read(self, sha: str) -> bytes | None:
        assert self._proc.stdin and self._proc.stdout
        self._proc.stdin.write(sha.encode("ascii") + b"\n")
        self._proc.stdin.flush()
        header = self._proc.stdout.readline()
        if not header:
            return None
        parts = header.decode("utf-8", "replace").split()
        if len(parts) < 3:           # "<sha> missing": a broken or partial tree
            return None
        size = int(parts[2])
        data = self._proc.stdout.read(size)
        self._proc.stdout.read(1)    # consume the trailing LF
        return data

    def close(self) -> None:
        if self._proc.stdin:
            self._proc.stdin.close()
        self._proc.wait()


def list_tree(repo: str, commit: str) -> list[dict]:
    """Recursively list a commit's tree.

    `-z` keeps paths verbatim. Without it git quotes anything non-ASCII, so
    `docs/notes-ü.txt` arrives as `"docs/notes-\\303\\274.txt"` and then never
    compares equal to the path the document shows.
    """
    raw = git(repo, "ls-tree", "-r", "-l", "-z", "--full-tree", commit)
    entries = []
    for record in raw.split(b"\x00"):
        if not record:
            continue
        meta, _, path = record.partition(b"\t")
        mode, otype, osha, size = meta.decode("ascii").split(None, 3)
        entries.append({
            "mode": mode,
            "type": otype,
            "sha": osha,
            "size": int(size) if size.isdigit() else 0,
            "path": path.decode("utf-8", "replace"),
        })
    return entries


def is_binary(data: bytes) -> bool:
    """git's own rule, and only as reliable as git's own rule."""
    return b"\x00" in data[:BINARY_SNIFF_BYTES]


def commit_metadata(repo: str, ref: str) -> dict:
    """Resolve `ref` to a commit and collect everything the header needs."""
    commit = git(repo, "rev-parse", f"{ref}^{{commit}}").decode().strip()
    tree = git(repo, "rev-parse", f"{commit}^{{tree}}").decode().strip()
    lines = git(repo, "log", "-1", "--format=%H%n%h%n%s%n%an%n%aI", commit) \
        .decode("utf-8", "replace").split("\n")
    return {
        "commit": commit,
        "tree": tree,
        "short": lines[1],
        "subject": lines[2],
        "author": f"{lines[3]}, {lines[4]}",
        "ref": ref,
    }


def toplevel(repo: str) -> str:
    """The repository root, or `repo` itself if git cannot answer."""
    try:
        return git(repo, "rev-parse", "--show-toplevel").decode("utf-8", "replace").strip()
    except GitError:
        return repo
