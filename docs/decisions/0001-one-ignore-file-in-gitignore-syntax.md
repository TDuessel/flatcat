# ADR 0001 — One `.flatcatignore`, in gitignore syntax

Status: accepted · 2026-11-17

## Context

A context document is built for one task. Files that the task does not need
are not neutral: they cost context and they dilute attention. So the tool
needs a way to leave paths out -- and that way has to be expressive enough for
"this whole directory", "these build artefacts", "everything but this one
file".

The question is what form the exclusion takes: a config file, command-line
flags, or a dedicated language.

## Decision

One file, `.flatcatignore`, at the repository root, in **gitignore syntax**.

Implemented is a documented subset: comments and blank lines carry nothing,
`!` re-includes, a trailing `/` means directories only, a pattern without `/`
matches the basename at any depth, a pattern with `/` is anchored at the root,
`**` crosses path components. The last matching rule decides.

The file is read from the **working tree**, not from the commit.

## Consequences

- Nobody has to learn a filter language. That was the whole point: the
  expressive power of gitignore is worth more than the small surprise of
  reusing a syntax from somewhere else.
- The last-match-wins rule and `!` behave as a reader expects from git, so a
  filter can be read the way a `.gitignore` is read.
- The file is small and reviewable. A reader can see exactly what a document
  was allowed to contain.
- Reading from the working tree means filters can be tuned without committing,
  and means the applied filter is **recorded in the document header** rather
  than being implied by the commit. The header carries the file name and the
  number of dropped paths; `--list-filtered` names them.

## Alternatives that lost

**A `[tool.flatcat]` section in `pyproject.toml`.** Only usable for Python
projects, invisible for every other repository, and it puts ignore patterns
somewhere nobody looks for them.

**Command-line flags only.** Fine for one or two exclusions, unusable for
twenty, and impossible to share across a team.

**A `flatcat.toml` with a schema of its own.** More expressive, and it would
have needed a spec, a parser and documentation. The expressive power is not
needed: the question is always "is this path in or out".

**Nested `.flatcatignore` files, as git allows.** Not implemented, and now
rejected on principle; see `docs/decisions/0002-no-nested-ignore-files.md`.
