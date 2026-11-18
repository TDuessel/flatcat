# ADR 0002 — The ignore file is never nested

Status: accepted · 2026-11-18

## Context

[ADR 0001](0001-one-ignore-file-in-gitignore-syntax.md) put one
`.flatcatignore` at the repository root, in gitignore syntax, and read it from
the **working tree**. Whether files below the root should also be read, as git
allows, was left open -- the question went to
`docs/issues/nested-ignore-files-are-not-read.md`.

The question is not how to implement nesting but whether the tool wants it at
all. What decides it is that the two halves of a run sit at different points in
time:

- the **entries** come from a commit -- the ref given with `-r`, by default
  `HEAD`;
- the **filter** comes from the working tree, as it stands *now*.

A nested file is scoped to its directory, and a directory only means something
relative to one tree. Read from the working tree, a nested file is applied to a
tree it was not written for; read from the requested commit, filter definitions
from two moments end up in one filter set, and the header could honestly name
neither.

## Decision

`flatcat` reads exactly one ignore file: the one at the repository root of the
**current working tree** (or the one named with `--ignore-file`). Nested
`.flatcatignore` files are never read -- not at any depth, not in any mode.

Any directory of any tree can still be scoped, because the language is
gitignore's: a pattern with `/` is anchored at the root (`tests/fixtures/`), a
pattern without `/` matches the basename at any depth (`**/fixtures/`), `!`
re-includes, the last matching rule decides. Nothing was given up that the
language cannot express.

## Consequences

- **One file, one moment, one scope.** Root, working tree, whole tree. The three
  belong together, and they stay consistent because nothing else is consulted.
- **The filter is a decision about the present, not a property of the commit.**
  A document about an older commit is filtered by the rules that hold now --
  deliberately, and visibly: the header names the file that was applied and how
  many paths it dropped. That is the answer to the silence an unread file would
  otherwise cause: the document says what it was filtered by.
- **A different filter for another commit is a flag, not a file on disk.**
  `--ignore-file <path>` makes it an explicit choice at the moment of the run.
  The regular filter is tuned without committing (ADR 0001); an alternative one
  is named on the command line. Two moments, two places -- they cannot be
  confused with each other.
- **The common case stays trivial.** Ninety-nine runs in a hundred want a
  document of the current state (`-r HEAD`), and for those a single root file is
  the whole story.

## Alternatives that lost

**Nested files from the working tree**, each scoped to its own directory. The
scope is a directory of the checkout; the document is about a commit. That
directory may not exist there, or may hold something else. A filter describing a
tree it is not applied to is worse than no filter.

**Root file from the working tree, nested files from the requested commit.** The
mixing the decision exists to prevent. Rejected on the principle, not on the
effort: it cannot be made consistent by working longer.

**Nesting only for `-r HEAD`.** The two moments coincide only if the checkout is
clean and on the requested commit -- an assumption, not a fact. A feature that
holds on a good day fails on the day it matters, and the 99% case does not need
it.

**A warning when a nested file is found.** Cheap to build, and it would not
change the outcome: the file stays unread. The header already states which file
was applied, and the tool's own rule is that a snapshot is not a working copy.
The door stays open if experience ever says otherwise.
