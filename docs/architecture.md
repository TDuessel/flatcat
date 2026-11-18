# Architecture

## Shape

`flatcat` is a pipeline with one direction and no state:

```
ref ──▶ commit ──▶ tree ──▶ entries ──▶ filter ──▶ bodies ──▶ document
        (rev-parse) (ls-tree)         (.flatcatignore) (cat-file)
```

Every arrow reads from the **git object store**. Nothing reads the working
tree -- except the ignore file, deliberately, so that a filter can be tuned
without committing (ADR 0001) -- and nothing writes to the repository. That
rule is what makes a document reproducible: the checkout may be dirty, may be
on another branch, or may not exist at all.

## Modules

| Module | Responsibility |
|---|---|
| `flatcat/git.py` | git plumbing: resolve a ref, list a tree, read blobs, decide what is binary |
| `flatcat/ignore.py` | `.flatcatignore`: parse the patterns, decide what a document keeps out |
| `flatcat/render.py` | entries to document: tree, fences, line numbers, the agent preamble |
| `flatcat/cli.py` | arguments, the order of the steps, the exit codes |

The dependencies point one way: `cli` knows the other three, `render` knows
nothing but its arguments, `ignore` and `git` know nothing but the standard
library. There is no plugin surface and no configuration file beyond
`.flatcatignore` -- the tool is small enough that a flag is cheaper than a
setting.

## Two decisions that shape the output

**Read from the object store, not the working tree.** A context document is
about a commit. If it described the working tree instead, two runs on the same
command line could disagree, and a reader could not tell which state it held.
The header therefore records `commit` and `tree`, not `HEAD`.

**The document carries two channels.** Headings and fences are the visual
channel: for a human and for any Markdown tool. Line numbers are the
orthogonal channel: a parser can rely on them because inlined content cannot
forge them. `--no-line-numbers` drops the second channel, so it is a mode for
reading by eye -- not for handing to a model.

## What the tool refuses to do

- It never summarises. Every file is either present verbatim or named as
  missing.
- It never filters silently. The header says which ignore file was applied and
  how many paths it dropped.
- It never edits. A snapshot is not a working copy.

## Open

`docs/issues/` lists what is known but not done. `docs/specs/` holds the
contract of the produced document; `docs/decisions/` holds the choices that
would be expensive to reverse.
