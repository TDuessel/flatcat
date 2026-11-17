"""`.flatcatignore` -- which paths a context document keeps out.

One file, at the repository root, in gitignore syntax. That syntax was chosen
deliberately: it is the one filter language nobody has to learn. What is
implemented is a documented subset:

    blank line, `#` comment            nothing
    trailing spaces                    ignored, unless escaped with `\\`
    `!pattern`                         re-includes an ignored path
    `pattern/`                         matches directories only
    `pattern` without `/`              matches the basename at any depth
    `pattern` with `/`, or `/pattern`  anchored at the repository root
    `*`, `?`, `[...]`                  within one path component
    `**`                               across path components

The last matching rule decides, exactly as in git.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

IGNORE_FILE = ".flatcatignore"


@dataclass(frozen=True)
class Rule:
    regex: re.Pattern[str]
    negated: bool
    directory_only: bool

    def matches(self, candidate: str) -> bool:
        return self.regex.fullmatch(candidate) is not None


class IgnoreRules:
    """An ordered list of rules. Empty means "keep everything"."""

    def __init__(self, rules: list[Rule]) -> None:
        self._rules = list(rules)

    def __len__(self) -> int:
        return len(self._rules)

    def __bool__(self) -> bool:
        return bool(self._rules)

    # -- construction ----------------------------------------------------

    @classmethod
    def parse(cls, lines) -> "IgnoreRules":
        rules = []
        for raw in lines:
            rule = _parse_line(raw)
            if rule is not None:
                rules.append(rule)
        return cls(rules)

    @classmethod
    def load(cls, path: str) -> "IgnoreRules" | None:
        """Read an ignore file. `None` means: there is no such file."""
        if not os.path.isfile(path):
            return None
        with open(path, encoding="utf-8") as handle:
            return cls.parse(handle.read().splitlines())

    # -- application -----------------------------------------------------

    def matches(self, path: str) -> bool:
        """True if the file at `path` (relative, POSIX) is filtered out."""
        candidates = _candidates(path)
        ignored = False
        for rule in self._rules:
            for candidate, is_self in candidates:
                if rule.directory_only and is_self:
                    continue          # `plan/` must not match a *file* `plan`
                if rule.matches(candidate):
                    ignored = not rule.negated
                    break
        return ignored

    def partition(self, entries: list[dict]) -> tuple[list[dict], list[dict]]:
        """Split `entries` into (kept, dropped), preserving input order."""
        kept, dropped = [], []
        for entry in entries:
            (dropped if self.matches(entry["path"]) else kept).append(entry)
        return kept, dropped


def _candidates(path: str) -> list[tuple[str, bool]]:
    """The path itself, then each ancestor directory.

    A rule that matches an ancestor directory also matches everything inside
    it -- that is what makes `plan/` cover `plan/2025/notes.md`.
    """
    parts = path.split("/")
    out = [(path, True)]
    for cut in range(len(parts) - 1, 0, -1):
        out.append(("/".join(parts[:cut]), False))
    return out


def _parse_line(raw: str) -> Rule | None:
    line = raw.rstrip("\r\n")
    line = re.sub(r"(?<!\\) +$", "", line)         # trailing spaces, unless escaped
    if not line or line.lstrip().startswith("#"):
        return None

    negated = line.startswith("!")
    if negated:
        line = line[1:]
    elif line[:2] in ("\\!", "\\#"):
        line = line[1:]                            # an escaped \! or \# is literal

    directory_only = line.endswith("/")
    if directory_only:
        line = line[:-1]

    anchored = "/" in line
    if line.startswith("/"):
        line = line[1:]
        anchored = True

    if not line:
        return None

    body = _translate(line) if anchored else r"(?:.*/)?" + _translate(line)
    return Rule(re.compile(body), negated, directory_only)


def _translate(pattern: str) -> str:
    """A glob, translated to a regular expression matched with `fullmatch`."""
    out: list[str] = []
    index, length = 0, len(pattern)
    while index < length:
        char = pattern[index]
        if char == "*":
            if pattern.startswith("**/", index):
                out.append(r"(?:[^/]+/)*")
                index += 3
            elif pattern.startswith("**", index):
                out.append(r".*")
                index += 2
            else:
                out.append(r"[^/]*")
                index += 1
        elif char == "?":
            out.append(r"[^/]")
            index += 1
        elif char == "[":
            end = _class_end(pattern, index)
            if end is None:
                out.append(re.escape(char))
                index += 1
            else:
                body = pattern[index + 1:end]
                if body.startswith("!"):
                    body = "^" + body[1:]
                out.append(f"[{body}]")
                index = end + 1
        elif char == "\\" and index + 1 < length:
            out.append(re.escape(pattern[index + 1]))
            index += 2
        else:
            out.append(re.escape(char))
            index += 1
    return "".join(out)


def _class_end(pattern: str, start: int) -> int | None:
    """Index of the `]` closing a `[...]` class, or None if it never closes."""
    index = start + 1
    if index < len(pattern) and pattern[index] in "!^":
        index += 1
    if index < len(pattern) and pattern[index] == "]":
        index += 1
    while index < len(pattern) and pattern[index] != "]":
        index += 1
    return index if index < len(pattern) else None
