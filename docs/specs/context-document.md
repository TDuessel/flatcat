# Spec: the context document

Status: **current**. The contract of the file `flatcat` writes. The tool may
grow; this document changes only when the format does.

## Shape

```
frontmatter      YAML, fenced by `---`
preamble         "# How to read this document"
tree             "# Directory tree", one fenced block
files            "# Files", one `## <path>` section per inlined file
not inlined      "# Not inlined", every path that is named but not shown
filtered out     "# Filtered out", only with --list-filtered
```

Sections after the preamble are present only when they have content.

## Frontmatter

| Key | Meaning |
|---|---|
| `title` | `<repo> at <short sha>` |
| `repo` | the repository directory name |
| `commit` | the full commit sha -- the provenance, the anchor for citations |
| `ref` | the ref as it was given on the command line |
| `tree` | the tree sha of that commit |
| `subject`, `author` | the commit's subject line and author with date |
| `files` | count of entries, split into inlined and not inlined |
| `filtered` | number of paths dropped, and which ignore file dropped them |
| `generated` | when the document was written |

## Rules the format holds to

1. **A file is either verbatim or named.** No summaries, no excerpts, no
   ellipses inside a file body.
2. **Silence is never ambiguous.** Filtered paths are counted in the
   frontmatter; `--list-filtered` names them.  Every other path that exists at
   the commit but is not shown is listed in `# Not inlined`, with a reason.
3. **Headings are the container's own.** The container uses `#` for its
   sections and `##` for a file path. Content is always inside a fence, so a
   heading inside an inlined file is not a heading and cannot be confused with
   one. This holds because the fence grows with its content.
4. **Paths appear exactly as git has them.** No quoting, no escaping. Paths
   are read with `git ls-tree -z`.
5. **A body is line-numbered by default.** The numbering is the channel a
   parser can rely on; `--no-line-numbers` is for a human reading by eye.

## Preamble

The preamble tells a reading agent that what follows is the current, static
state of a commit, that the files need not and must not be read again with
tools, and that this document is not a working copy. It is part of the format,
not decoration: without it the document is a pile of text, and an agent will
reach for a shell to confirm what it is already holding.
