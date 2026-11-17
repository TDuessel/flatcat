# Nested ignore files are not read

Status: open · Opened: 2026-11-17

`flatcat` reads exactly one `.flatcatignore`, at the repository root. Git
allows a `.gitignore` in every directory, scoped to that directory, and the
habit carries over: the first person who wants "ignore `fixtures/` in the
tests directory only" will put a file in `tests/` and it will be read by
nobody.

Two ways it can be silent:

- The file is simply not found, and the document contains what the author
  meant to leave out -- visible only to someone who knew what to expect.
- The pattern is written as if it were scoped, but it is matched against the
  root, so a bare `fixtures/` also drops `docs/fixtures/`.

Neither is a wrong answer today; both are a wrong answer tomorrow. The
question to settle first is not how to implement nesting, but whether
`flatcat` wants it at all: a single file stays reviewable, and twenty scattered
files stop being a description of what a document contains.

Deciding this is the precondition. Implementing it is the easy part.
