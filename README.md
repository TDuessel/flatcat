# flatcat

One git commit, flattened into one document.

`flatcat` reads a commit **from the git object store** -- never from the working
tree -- and writes a single Markdown file containing

1. a header that pins the commit, the tree hash and what was left out,
2. a short note telling an agent how to treat the content,
3. the directory tree,
4. the contents of every text file, line-numbered,
5. an explicit list of what is *not* inlined.

The output is meant to be handed to a language model as file context. It is
therefore built to make silence unambiguous: whatever is missing is named.

## Install

```bash
python3 -m pip install -e .
flatcat --help
```

## Use

```bash
flatcat -C ~/work/mymcp-extra -r v0.5.1 -o context.md
flatcat -C ~/work/mymcp-dev -r HEAD --tree-only
flatcat -r HEAD~3 --max-bytes 50000 --no-line-numbers
```

| Flag | Meaning |
|---|---|
| `-C`, `--repo` | a path inside the repository (default `.`) |
| `-r`, `--ref` | the commit-ish to render (default `HEAD`) |
| `-o`, `--out` | output file, or `-` for stdout |
| `--max-bytes` | budget for inlined file bodies (default 200000) |
| `--tree-only` | structure only, no file contents |
| `--no-line-numbers` | for reading by eye, not for a model |
| `--no-ignore` | do not read `.flatcatignore` |
| `--ignore-file` | use another ignore file |
| `--list-filtered` | also name the paths the filter dropped |

## `.flatcatignore`

One file, at the repository root, in `.gitignore` syntax. Anything it matches
is left out of the document.

```gitignore
# Transient, branch-only material never belongs in a context document.
plan/

# Build and cache noise.
__pycache__/
*.pyc

# Large generated files.
docs/api/**
```

The syntax is gitignore's on purpose: it is the one filter language nobody has
to learn. What is implemented is a documented subset -- the last matching rule
decides, `!` re-includes, a trailing `/` means directories only, a pattern
without `/` matches the basename at any depth, `**` crosses path components.
Comments and blank lines are ignored; trailing spaces are ignored unless
escaped with `\`.

The ignore file is read from the **working tree**, not from the commit, so
filters can be tuned without committing. Which file was applied, and how many
paths it dropped, is recorded in the document header.

## Conventions

`flatcat` follows the house workflow: it is a single tool on `master`, its
lasting decisions live in `docs/decisions/`, open gaps in `docs/issues/`, and
the document format is a contract in `docs/specs/`.
