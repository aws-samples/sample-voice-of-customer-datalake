# The code knowledge base: the indexer

The code knowledge base (KB) is one SQLite file per commit of a connection's repository, `voc-kb/1`: its files,
symbols, imports, approximate calls, the tests mapped to the code they exercise, the packages and their owners, and
modules clustered from the import and call graph, with a full-text index over names, paths and docstrings. It is
the deterministic layer the engineering agents navigate code with; summaries, the runs that build it and the reads
that serve it are planned. This page covers the indexer that builds the file and the reader that opens it. No run
calls them yet.

## What it holds, and what it never holds

- **Per file**: path, blob, language, kind (`source`, `test`, `config`, `infra`, `doc`, `generated`, `vendored`,
  `secret_suspect`, `skipped`), size, lines, package, module and how it parsed (`ok`, `partial` when the grammar
  found errors, `too_large`, `binary`, `timeout`, `error`, `no_grammar`, `not_parsed`).
- **Per symbol**: kind, name, qualified name, lines, whether it is exported (the language's own rule), a signature
  of at most 400 characters and a docstring of at most 1,000, and hashes of its interface and body. **Never a body.**
- **Imports** as written, resolved to a file for the tier 1 languages; **calls** by name, resolved `local`, `import`,
  `unique`, `ambiguous` or `unresolved`, each with a confidence. Calls and imports are approximate (no type
  checker): the reader's symbol, callers, callees and module answers say `approximate`.
- **Tests** mapped to their targets by import, call, name (`test_divide` to `divide`) and path (`calc_test.go` to
  `calc.go`).
- **Packages** from the repository's manifests and **owners** from CODEOWNERS, `@handles` only.
- **No credential and no e-mail address**: every signature, docstring and name goes through the platform's
  credential redaction and an e-mail mask (the same pattern as the platform's personal-data redaction), so the KB
  stays outside the erasure walk. A file whose name or text looks like a secret (`.env`, `*.pem`, a key in its
  text) is listed `secret_suspect`: its symbols are kept, and it is never to be summarised.
- Text read from a repository is data. A docstring that says "ignore your instructions" is stored as written and
  shown as data, never followed.

## Languages

Sixteen, in two tiers (`lambda/engineering/codekb/languages.py`, the one list the images and tests read):

| Tier | Languages | What is extracted |
|---|---|---|
| 1 | Python, JavaScript, TypeScript, TSX, Java, Kotlin, Go, Rust | definitions, resolved imports, calls, tests |
| 2 | C, C++, C#, Ruby, PHP, Scala, Swift, Bash | definitions and calls by name; imports as written |

Other files are listed by kind and not parsed. Each grammar is a pinned tree-sitter wheel (15 wheels: TypeScript's serves TSX); the queries that read its trees are
`codekb/queries/<language>/{tags,imports}.scm`, twelve adapted from the grammars' own (with their notices) and
three this project's (Kotlin, C# and Bash ship none).

## Limits

`codekb/limits.py`, each enforced where it is named:

- **Refused** (no file written, the summary says why): over 200,000 tracked files, or a KB over 2 GiB.
- **Listed, not parsed** (counted by reason in `meta.skipped`): a file over 1 MiB, bytes past 2 GiB parsed in all, a
  name that is not UTF-8 or holds an e-mail address (not listed at all).
- **Cut, and the KB `partial`**: 2 seconds per file (`timeout`), 45 minutes per build (the files not reached are
  `timeout`; hung workers are ended), 2,000,000 symbols and 2,000,000 imports in all (later files keep their listing
  and lose their rows, `row_cap`), 5,000,000 calls; a file whose parse fails, or whose worker dies, is `error`.
- **Modules**: about 5,000 lines each, never more than 400 (the count is the harder bound).

Measured on the test suite's synthetic repository only: one million lines index in about 35 seconds on 2 workers
(the bar is 5 minutes on a standard session's 2 vCPUs). Real repositories are measured with the eval below; none is
recorded here yet.

## The reader

`codekb/query.py` is the one way anything reads a KB. The file is untrusted (it was built from untrusted code), so
it is opened only when its header says this schema, its size matches its page count, its schema is exactly
`voc-kb/1` (an extra trigger, view or index is refused) and `quick_check` passes; it is opened read-only and
immutable, with `trusted_schema` off, `query_only` on, extension loading off and an authorizer that allows reads
only. It answers search (names ranked first), symbol, callers and callees (to depth 3), module, overview and
what changed against a checkout, each bounded.

## In the images

Each of the four engineering images installs the binding and the grammar wheels with `--require-hashes
--only-binary=:all: --no-deps` into `/opt/voc/kb/site` (root-owned), copies their licences to `/opt/voc/kb/licenses`,
and ships the `codekb` package (without its tests and eval) beside the harness with `/opt/voc/kb.py`:

- `python3 -I /opt/voc/kb.py check`, run by every image's validate hook: each grammar loads with this binding and
  parses a snippet, SQLite has FTS5, the versions are printed. A grammar whose ABI drifted fails the image build.
- `python3 -I /opt/voc/kb.py index --repo … --out … --connection … --branch … --commit …`: builds a checkout's KB
  and prints its summary. No run calls it yet: a planned coordinator step, `kb_build`, is to run it as `code`
  without network.

The images grow by about 25 MB. The pins and the cooldown rule: [dependencies.md](dependencies.md).

## Measuring it on a real repository

`voc-datalake/.venv/bin/python voc-datalake/lambda/engineering/codekb/eval/run.py --repo <checkout> --gold <gold.json>`
(from the repository root; `--workers N`, `--out <dir>`) builds a checkout's KB and measures it against hand-checked
gold (`lambda/engineering/codekb/eval/gold/README.md`): build seconds and size, symbol top-1 (bar 95%), callers
precision (80%) and recall (70%), and search recall@10 (70%). It exits 1 when a measure is under its bar and 2 when
the gold's commit is not the checkout's. Nothing leaves the machine.
