# Code audit detectors

Small scripts in `scripts/audit/` that find the dead and duplicated code the other gates miss: the patterns that
earlier manual audits found by hand, turned into something you can re-run. Every one is a step of `scripts/validate.sh`
(see [In the gate](#in-the-gate)), so a change that adds a finding fails the gate. Run them before an audit or a
clean-up too, inspect every finding, then delete, consolidate or allowlist it with a reason.

```bash
npm run audit:code     # every detector (scripts/audit/run-all.sh): exit 0 clean, 1 findings, 2 error
npm run test:audit     # the detectors' own tests: pytest scripts/audit + node --test scripts/audit/*.test.mjs
npm run lint:audit     # ruff + pyright over scripts/audit
node scripts/audit/ts_locale_keys.mjs --help   # any one detector, with its own flags
```

| Detector | Finds | Time |
|---|---|---|
| `py_reachability.py` | Python no deployed entry point can execute | ~5 s* |
| `py_env_contract.py` | CDK env vars a function never reads, reads of vars never set, dead `os.environ.get` fallbacks | ~4 s* |
| `py_iam_contract.py` | grants on resources no code of the role names | ~3 s* |
| `py_layers.py` | layer libraries no attached function needs, few of them need, or the runtime already ships | ~5 s* |
| `py_route_callers.py` | API routes with no product caller | ~1 s |
| `py_stored_attrs.py` | DynamoDB attributes written but never read | ~3 s |
| `stack_outputs.py` | CloudFormation outputs scripts and docs read that no stack declares | ~1 s |
| `repo_contracts.mjs` | undocumented or unread CDK context keys, `cdk.json` flags for unused modules, npm scripts nothing runs or that name missing files, orphan script files | ~2 s |
| `doc_contract.py` | docs and steering that cite missing files, anchors, paths or routes, or a handler list out of step with `lambda/api/` | ~2 s |
| `ts_reachability.mjs` | TS declarations and members nothing live reads | ~25 s |
| `ts_union_members.mjs` | string-union members nothing produces | ~17 s |
| `ts_locale_keys.mjs` | English locale keys nothing reaches (`--delete` removes them from all 9 locales) | ~1 s |
| `ts_api_callers.mjs` | SPA API functions only specs call, with their route | ~5 s |
| `clones_struct.py` / `.mjs` | renamed and near clones (Python / TS+JS) | ~9 s / ~4 s |
| `patterns.py` | re-implementations of helpers the platform already has | ~5 s |
| `py_sfn_errors.py` | Step Functions `Retry` / `Catch` error names no Lambda of the task can report | ~1 s* |
| `py_shared_constants.py` | one constant value kept in several modules that ship together | ~3 s* |
| `py_dead_params.py` | defaulted parameters no call passes, arguments every call spells the same, dead JSON-config fallbacks | ~5 s |
| `py_doc_refs.py` | comments and docstrings naming code, paths or routes that do not exist | ~9 s* |
| `clones_struct.py --kind function` | small whole-function copies (from 8 nodes) whose copies could share one home | ~10 s* |
| `ts_prop_usage.mjs` | optional component props no production call site passes | ~8 s |
| `ts_css_tokens.mjs` | CSS custom properties, keyframes and classes nothing uses | ~1 s |
| `ts_mock_routes.mjs` | dev-mock routes no SPA call reaches, mock exports nothing imports | ~1 s |
| `ts_stale_refs.mjs` | comments naming a file, a test (a claimed pin) or an identifier that no longer exists | ~4 s |
| `ts_name_twins.mjs` | one small helper declared under the same name in two modules of a package | ~2 s |
| `ts_query_keys.mjs` | TanStack Query keys spelled inline where another file spells or owns them | ~2 s |

\* plus one ~15 s offline synth, cached in `.cache/audit/` and shared by every detector marked so.

## How to run and read them

`run-all.sh` discovers detectors by a marker comment, `audit-detector:`, in the first 5 lines of a
`scripts/audit/*.py` / `*.mjs` file. Libraries (`audit_common.py`, `audit_common.mjs`, `py_assembly.py`, …),
fixtures and tests carry none. Each detector runs from the repo root on the real tree with
`--json .cache/audit/<name>.json`. The umbrella prints one row per detector (status, seconds, first report line)
and the first lines of each failing report; `.cache/audit/<name>.log` holds the full report and `summary.json`
the exit codes. `--list` prints what it would run. Env: `PYTHON_BIN`, `AUDIT_OUT`.

**The contract every detector keeps** (shared code in `audit_common.py` / `audit_common.mjs`; `contract.test.mjs`
checks that `--help` exits 0 and offers `--json` on every discovered detector):

- `--help` prints the usage and exits 0. `--json` alone prints the JSON report (`{tool, summary, findings, …}`)
  INSTEAD of the text one; `--json PATH` writes it there AS WELL.
- The first text line is the summary: `<tool>: N finding(s); <what it scanned>`.
- Exit `0` clean, `1` findings, `2` the scan cannot be trusted: a bad allowlist, an unknown bundling step, or a
  vacuity guard (each detector checks it saw a plausible number of files, functions or symbols).
- One test-path rule for every tool: tests, specs, `test-support/`, `__fixtures__/`, `*-fixtures.ts` and dev
  mocks are not production code.
- Tests plant an instance in a temp dir, prove it is reported, and prove a legitimate look-alike is not.

**Allowlisting.** `scripts/audit/allowlists/<tool>.json` is `{"entries": [...]}`. Every entry needs a `reason`
(else exit 2). An entry that excuses nothing is reported as a `stale-allowlist` finding on a full run, so a list
cannot outlive the code it excuses. The entry shape depends on the tool:

| Tools | Entry | Matches |
|---|---|---|
| `py_*`, `ts_*` and the repository-contract detectors | `{"key", "kind"?, "reason"}` | the finding key; `*` = any characters (`*::AVATARS_ENABLED`), `kind:<kind>` = a whole documented pattern, `"kind"` narrows to one kind |
| `clones_struct.*` | `{"files": [globs], "name"?, "reason"}` | a group whose EVERY copy's file matches a glob (and, with `name`, one copy is that function) |
| `patterns.py` | `{"rule", "path" (glob), "scope"?, "contains"?, "reason"}` | one finding of a rule; `scope` is the enclosing function, so the entry survives line shifts |

Path globs use `**` for any directories and `*` within one segment. Keep clone globs to the exact files of the
group, so a new copy elsewhere is still reported. `allowlists/native_title.json` is no detector's: it is the per-file
ratchet of native `title` attributes that `frontend/src/theme/tooltipUsage.test.ts` reads.

## Dead code

Finding keys carry no line numbers: `lambda/shared/api.py::read_earliest_date`,
`VocApiStack/ChatApiD29796E1::FEEDBACK_TABLE`, `GET /memory/stats`, `frontend:src/api/client.ts#api.getPersonas`,
`common:nav.oldLabel`.

### Python and its CDK contracts (`py_*.py`)

**How they see the deployed code.** `cdk.out` exists only after a Docker-bundled synth, so they do not read it.
`py_assembly.py` runs `bin/voc-datalake.ts` like `lib/test-support/synth-app.ts` does (offline, bundling
skipped; a lockstep test pins this) with a preload (`py_capture_bundling.cjs`) that records each asset's bundling
command, then replays its `cp` / `mkdir` / `if [ -f ]` / `find -prune` steps over the source tree. That gives each
Lambda's exact file set and import root (`api/projects.py` is `projects` in one bundle and `api.projects` in
another); an unknown step is exit 2, never a guess. A second synth flips every optional feature, so context-only
Lambdas and env vars are known. `--refresh` re-synthesizes; `--cdk-dir` audits another tree; `--no-allowlist`
reports everything.

| Detector | How | Kinds |
|---|---|---|
| `py_reachability.py` | AST reachability per bundle from the template's handler string, through imports, attribute chains, route / validator decorators, `import_module` (literal, constant or `f'agents.nodes.{kind}'`), `getattr` / ASL / conductor string dispatch, third-party overrides and dunders, to a fixed point. `__all__` is not a use. `--why PATH::QUALNAME` prints the chain that reaches a symbol. | `dead`, `test-only`, `unused-reexport`, `unreached-module`, `unbundled-module` |
| `py_env_contract.py` | template env per function vs the live code of its bundle | `set-never-read`, `read-never-set`, `read-never-set-fatal`, `dead-fallback`, `dead-fallback-empty` (the `''` import-under-test default, excused as a kind) |
| `py_iam_contract.py` | grants on tables, buckets, queues, topics, secrets, functions, state machines and user pools that no function of the role can name (env var, physical-name literal, self re-invoke); event sources, DLQs and notifications are wiring, never judged | `grant-unused` |
| `py_route_callers.py` | `@app.<verb>(path)` with no caller in the SPA, stream tools and plan writes, MCP tools, agent runtime, plan-step delegates, the static widget or Python delegates; the method is read near the literal. The inverse: a request no route serves (`route_targets.py`, below) | `no-caller`, `weak-caller-only`, `method-uncalled`, `called-no-route` |
| `py_stored_attrs.py` | attributes in `put_item` / `update_item` items, `Item=` builders, write-helper arguments and `SET` / `ADD` targets that no reader names (Python, stream, SPA, widget, JSON) | `written-never-read` |

**`lambda_dynamodb_grants.py`: the strict IAM manifest (not a detector).** From the same assembly it derives every
Python Lambda role's entry files, the tables its functions name by env var and its DynamoDB actions per table
(inline, attached and managed policies, in any stack), into `voc-datalake/lib/stacks/lambda-dynamodb-grants.json`
(`--write`), which `lambda/shared/test/strict_iam.py` enforces on every moto call of the backend suite;
`test_lambda_dynamodb_grants.py` (the detector tests' step) fails when the file differs from the stacks.

**`py_layers.py`: what the dependency layers ship.** `py_assembly` also records each `LayerVersion`: its
source dir and bundling command. Per layer, `requirements.txt` is resolved offline against the installed metadata
of the interpreter running the detector. In the gate that is `voc-datalake/.venv`, which CI installs from the
same files; `--site-packages DIR` points elsewhere. From that metadata it takes:

- each distribution's version and its `Requires-Dist`, with markers evaluated for the Lambda arm64 Python 3.15
  runtime and requested extras followed;
- its import names and size, from `RECORD`.

The `rm -rf /asset-output/python/…` steps of the bundling command say what the layer strips. For each function
attached to the layer, `py_reachability` gives the modules and defs that run. The detector collects the
third-party imports they execute: at module level, in class bodies and in live functions. `if TYPE_CHECKING`
imports do not count, and imports under an `ImportError` guard are optional. A live string equal to a layer
import name also counts (`BeautifulSoup(html, 'lxml')`). From those roots it adds the library modules they load,
through every unguarded import of the libraries' own code. That is how pydantic is reached through Powertools'
event handler while bs4 never pulls in lxml.

| Kind | Key | Means |
|---|---|---|
| `unused-distribution` | `<stack>/<layer>::<dist>` | no attached function reaches it |
| `narrow-distribution` | same | reached by under a third of the layer's functions and ≥ 2 MB (`NARROW_MB`): a split candidate |
| `runtime-provided` | same | the Lambda runtime ships it (`RUNTIME_PROVIDED` in `layer_dists.py`; a test checks the list against the image when Docker has it) and the layer does not strip it |
| `runtime-conflict` | `<layer>::<dist>-><runtime dist>` | a layer library requires a stripped runtime package at a version the runtime lacks |
| `version-mismatch` | `<layer>::<dist>` | the venv's version does not satisfy the requirement, or the venv lacks it (it is then not judged); refresh the venv with the layer requirement files |
| `missing-distribution` | `<function>::<import>` | the function's own live code imports a third-party name no attached layer and not the runtime provides |
| `unused-layer` | `<function>::<layer>` | the function reaches nothing the layer ships |

Sizes come from the venv's `RECORD`, so they are those of the venv's platform. They are deterministic per
platform and used only against the 2 MB line. Real arm64 sizes are in
[lambda-sizing.md → Dependency layers](lambda-sizing.md#dependency-layers).

**`called-no-route`: a call with no route.** The requests are the probes of `frontend/mock-coverage.json` (one per
SPA `fetchApi` call site; `check:mock` keeps it complete) and the stream Lambda's internal-API calls (`method:` and
`path:` literals in one object). A request is served by a Powertools route (the handlers' decorators and the routers
a handler mounts with `include_router`) or by an EXPLICIT API Gateway method in `lib/stacks/*.ts` (the stream behind
`/chat/stream`, webhooks, `/mcp/global`; the CDK route tests pin the Python ones to their handler). A `{proxy+}` is
not a route: it passes the path to a Lambda that answers 404, so a button that calls such a path fails at run time
although every deploy succeeds. Key: `POST /integrations/{}/test` (the call site's own path template).

**Why the reference tools miss these.** vulture matches bare names repo-wide (one `.clear()` keeps every
`clear`), counts `__all__` as a use and knows no entry points. Env names, grants, routes and attributes are strings
across a language boundary, which no linter joins; the CDK route tests check gateway ↔ handler, never handler ↔
caller.

**False-positive classes.** A name built at run time (`_int_env(name)`, a wildcard ARN) is not judged. A route
whose last segment is a typed union (`${action}`) needs an entry. `py_route_callers` counts any product literal, so
a route whose only caller is a DEAD SPA wrapper surfaces only after `ts_api_callers` removes the wrapper: run the
TS pass first.

### TypeScript (`ts_*.mjs`)

They load the repo's three programs (SPA `tsconfig.test.json`, stream `tsconfig.json`, CDK `tsconfig.json` +
`tsconfig.tools.json`) with the repo's own `typescript`, so types resolve as in CI. `--program` limits a run;
`--no-allowlist` reports everything.

- **`ts_reachability.mjs`** (`dead`, `test-only`, `write-only`, `dead-type`, `never-written`). One pass resolves every identifier
  into read, write, dynamic or escape edges (the work of `findReferences` for every declaration in one walk;
  `--evidence` re-checks each finding with the real one). Structural flow links members wherever a value moves
  between types (contextual types, arguments, returns, `as` / `satisfies`, spreads, `implements`, Array / Promise
  payloads); a value reaching `any`, an index signature or a library type counts as read. Liveness is a fixed point
  from the real entries (`main.tsx`, every `import()`, the stream handlers, `bin/`, the ts-node scripts), solved
  again with every spec as a root to tell `test-only`. Type-only members show with `--all-members` (kind
  `unread-type-member`).
  `never-written` is the reverse of `write-only`, a dead knob: an optional member of an exported `*Options` /
  `*Props` / `*Deps` / `*Config` shape under `lib/` or `scripts/` that live code reads but that nothing, production or
  test, sets and no other type's member flows into (for example an options field always left at its `?? 90`
  default).
- **`ts_union_members.mjs`** (`never-produced`, `unused-member`). Every string literal is a produce, compare,
  key, decoder or table read; a producer counts when its contextual type is that union, a superset or a narrower
  union of its members. Template literals and Python f-strings are wildcards; backend Python / JSON strings produce.
- **`ts_locale_keys.mjs`** (`unreached-key`). Reuses `frontend/scripts/i18n-keys.mjs`, then literal, template
  (wildcard), prefix, `returnObjects` and plural-base matching over the production source; a one-word literal counts
  only in a key position (`t()`, `i18nKey`, a `…Key` property or attribute), a key path anywhere.
- **`ts_api_callers.mjs`** (`test-only`, `uncalled`). `findReferences` on every request function in
  `frontend/src/api`, delegate chains solved to a fixed point, each finding with the route it requests.
- **`ts_stale_refs.mjs`** (`missing-file`, `missing-test`, `missing-identifier`). Reads every comment range of
  the SPA, the stream Lambda and `frontend/mock-*.js` (the AST's leading / trailing comment ranges) sentence by
  sentence. A path-shaped token must resolve from the file's directory, a package root, the repo root, or as a
  suffix of a `git ls-files` path (a `.js` ESM specifier through its `.ts`); a test token, or any path in a
  sentence that claims a pin (`pinned by`, `lockstep`, `fails when`), is `missing-test`: a guard someone believes
  in that does not exist (for example a comment naming a lockstep test that was never written). In production
  files a backticked camel / snake identifier of 5+
  characters must appear in some code of the repo (identifiers and string literals of TS/JS, Python without
  comments, JSON incl. the locale catalogues, shell, YAML; never `scripts/audit/` itself). Skipped: URLs, globs,
  runtime artefacts (`config.json`, `mcp.json`), product names (`Node.js`), history clauses (`was`, `old`,
  `renamed`, `used to`, … near the token), absence statements (`no \`X\``, `rather than a \`X\``) and plural
  forms judged by their base. Key `<path>::<token>`.
- **`ts_name_twins.mjs`** (`identical`, `near`, `same-name`). Per package (SPA, stream), every top-level
  function / arrow with a lowercase or `use*` name; a name declared in 2+ production modules is `identical`
  (same renamed-token shape, `clones_struct.mjs`'s normaliser), `near` (>= 0.7 of its shape 4-grams, bodies of 8+
  nodes) or `same-name` (different bodies, one exported: two meanings of one name invite the wrong import).
  PascalCase components and `normalize*` seams are skipped. Key `<pkg>:<name>`.
- **`ts_query_keys.mjs`** (`inline-shared`, `inline-beside-constant`). In SPA production code, an array literal
  with a string head as a `queryKey:` value or a QueryClient call's first argument is a key site; one held by a
  declaration named `*Key` / `*Keys` / `*KEY` is a key constant. The head is the first element, joined with the
  second when that is a string too. Reported: a head written inline in 2+ files, or inline while a constant owns
  it. One file repeating its own private key is the `projectQueryKeys.ts` rule and is not reported. Shared keys
  live in `frontend/src/api/queryKeys.ts`. Key `qk:<head>`.

**Why the reference tools miss these.** knip counts a spec import as a use, cannot see object members, and
`--production` still sees `api` itself used; tsc only reports unused locals.

**False-positive classes.** Text-pinned lockstep exports and test seams; CSS custom properties and Recharts
`dataKey` strings; platform-produced union values (`Notification.permission`); wire and decoder shapes; a call
through a computed member (`api[name]()`). For `ts_stale_refs`: a file of another repository or a sample path
named in prose (allowlisted with the reason). For `ts_name_twins`: per-domain helpers that share a verb on
purpose (`toDraft` in each editor's draft module).

**Known false negatives.** `ts_locale_keys` counts a one-word literal (no `.` or `:`) only where a key goes (a `t()`
argument, `i18nKey`, a `…Key` property or attribute), so a key whose name is also an ordinary string elsewhere
(`'issues'` in a stop-word list) is reported. A key path (`'a.b'`, `'ns:key'`) still counts wherever it stands, so a
dotted key copied into an unrelated string looks reached. The other side of the rule is a false positive: a one-word
key reached only through a variable taken from a list (`['positive', …]`, then `t(label)`) is the allowlisted class
"keys built from a variable holding the whole key".

### Contracts and stale pointers (`py_sfn_errors.py`, `py_dead_params.py`, `py_doc_refs.py`)

- **`py_sfn_errors.py`** (`unknown-error-name`). Every state machine of the synthesized templates is decoded (`Fn::Join`
  pieces and `DefinitionSubstitutions` resolved), each Task joined to its Lambda, and every `ErrorEquals` name that
  is not `States.*` / `Lambda.*` / `Sandbox.*` must be the `__name__` of an exception class defined in that
  Lambda's bundle, or a builtin. A module-level alias (`Old = New`) does not count: Lambda reports
  `type(error).__name__`. This catches a workflow that retries on `BedrockThrottlingException` while the code
  raises `BedrockThrottlingError`, a retry that never fires. Key
  `<stack>/<state machine>::<error name>`.
- **`py_dead_params.py`** (`dead-default`, `constant-arg`, `config-fallback`). For functions whose bare name is
  defined once in `lambda/` + `plugins/` (tests included), not decorated and never escaping as a value or a string,
  every call is bound to the parameters. It reports a default no call overrides, a parameter every production
  call passes the same literal (and no test varies), and `cfg.get('key', default)` on a bundled JSON file that
  always has the key. Keys `<path>::<qualname>(<param>)` and, for `config-fallback`,
  `<path>::<qualname>::<file.json>:<key path>`. ruff `ARG` checks the body, not the callers.
- **`py_doc_refs.py`** (`missing-name`, `missing-path`, `missing-route`). Comments and docstrings of production Python: a back-ticked
  identifier or `name()` (≥ 4 characters) must exist as a code token anywhere in the repo or the installed
  libraries; a repo path must exist; `VERB /path` must match a handler route, a shared router or a gateway method
  of the synthesized app (`{proxy+}` matches deeper paths). A sentence saying the thing is gone (`used to`,
  `removed`, `legacy`, …) is history and skipped. Key `<path>::<reference>`.
**`ts_prop_usage.mjs`: component props by call site** (`never-passed`, `test-only-prop`; advisory
`always-passed`). The SPA program's checker resolves every JSX element to its component (through imports, not by
name), so each top-level PascalCase component's repo-declared optional props are judged against what its call
sites pass (attributes, non-empty children). `never-passed`: no site, production or spec, passes the prop, so its
default branch is the only one that runs. `test-only-prop`: only specs pass it (the other branch exists for the tests). Skipped: a
component with a production `{...spread}` site, one used as a value (`component={X}`, a table of components), one
handed to a library attribute that clones it (Recharts `tick={<X />}`), and the exports of a module loaded with
`import()`. `always-passed` (every one of at least 3 production sites passes an optional prop) is printed and in
the JSON `advisory`, never a finding: an optional prop with a sensible default is often right even when today's
callers all set it; make it required when the fallback is dead weight (as `ConfirmModal.confirmLabel` is). Key
`src/components/X/index.tsx#X.prop` (`<file>#<Component>.<prop>`).

**`ts_css_tokens.mjs`: unused CSS** (`unused-property`, `unused-keyframes`, `unused-class`). Reads
`frontend/src/**.css`: custom properties, `@keyframes`, plain class selectors and `@utility`. A use is a `var()`
or keyframe name in an ordinary declaration, an `@apply`, or the token in the production source (`src/`,
`index.html`, `public/`). Tailwind v4 `@theme` variables count through the utilities they generate
(`--color-foo` ← `bg-foo` / `text-foo` / `border-foo` / …, `--animate-foo` ← `animate-foo`, `--font-*`,
`--radius-*` ← `rounded-*`, `--shadow-*`); Tailwind only generates a utility it sees written in full, so a
template (`` `text-${tone}` ``) uses none, while a template head keeps a plain class family (`` `badge-${t}` ``) or
a property family (`` `var(--chart-${n})` ``) alive. A definition's own value is an edge, solved as a fixed point:
`--card-fg` read only by a dead `--color-card-fg` is dead too. Library namespaces (`--xy-*`, `.react-flow__*`,
`--tw-*`) and preflight's variables are never judged. Key `css:--x`, `css:@keyframes x`, `css:.x`.

**`ts_mock_routes.mjs`: the dev mock against the SPA** (`mock-only`, `mock-export-unused`). Every route of
`frontend/mock-*.js` (`'METHOD /path'` keys and literals, `{method, pattern}` objects, `['METHOD', /re/]` rows,
`pathname === '/x'`, other `/^\/…/` regexes with any method) is matched against the probes of `mock-coverage.json`,
which `check:mock` keeps equal to the SPA's call sites (`fetchApi` and raw `fetch` of the API base). A domain
module's patterns are relative to its mount, so a route matches the probe path or any `/`-suffix of it. A template
call (`` `${pinPath(…)}/${action}` ``) needs one probe per action. `mock-export-unused`: an `export` of a mock
module no other frontend file imports (knip's project excludes the mocks). The presigned-upload fakes (`/mock-*`)
and `/__mock/*` controls are never judged. Key `mock-server.js::GET /path`, `mock-x.js::export name`.

## Similar code

### jscpd's `vi.mock` ignore patterns (an owner-approved gate exception)

The last three `ignorePattern` entries of `.jscpd.json` take a spec's `vi.mock(...)` calls out of jscpd's token
comparison: one on a line of its own, one whose arrow factory ends on the next line, and one whose factory is a block
up to its closing `})`. Every spec mocks the same modules the same way, and jscpd counted those blocks as clones a
spec cannot share (Vitest hoists `vi.mock` per file). **The owner approved them on 2026-11-17.**
They match only a line that starts with `vi.mock(` at its first column: every such line in jscpd's paths is in a
spec (`*.test.ts[x]`) or in the one spec-only fixture module the Prioritization specs import first
(`frontend/src/pages/Prioritization/prioritization-mock-fixtures.ts`), never in code that ships. A pattern that
reaches anything else needs the owner's approval again.

### `clones_struct.py` (Python) and `clones_struct.mjs` (TypeScript / JavaScript)

**Finds** the same statements and expressions in the same order with other names and literals: the renamed
clones jscpd cannot see, because it compares token text. Each module is parsed (`ast`, or the repo's
`typescript`). A fragment is a function body (signature included) or a window of `--window` (3) consecutive
statements, turned into a stream of node kinds with identifiers renamed per fragment (`i0…`, attributes `a0…`),
literals reduced to their type, and JSX tags / attribute names kept verbatim. It reports:

- **`function`**: identical streams;
- **`near-function`**: blinded 4-grams overlapping by at least `--similarity` (0.8, sizes within 30 %), clustered;
- **`statements`**: identical windows, adjacent ones merged.

Fragments under `--min-nodes` (Python 40, TS 60) are ignored, nested groups dropped, and only groups spanning two
files reported (`--same-file` adds more). Pass paths to scan only those (the vacuity floor is then 1 and the
allowlist is not judged stale); `--include-tests` adds tests. Read `[3] near-function, ~58 nodes, 3 copies,
similarity >= 0.89` as three functions of ~58 nodes whose least similar pair shares 89 % of its shape; look at what
differs (a limit, a message, a key) and decide: one helper, or a deliberate copy.

**False-positive classes.** Copies that must stay separate (`plugins/_shared` vs `lambda/shared` are separate bundles; the SPA and the stream Lambda share code only through
`@stream`, so a copy between them is a finding: since 8.00.00 the approval cards parse with the stream tools' own
schemas, and the `*.lockstep.test.ts` that remain pin a side to the Python, or the plan step's requests to the
cards' executors); request validators with per-route limits and wording; small React components sharing
Tailwind vocabulary; CDK builders repeating one construct per Lambda (the IAM policy size split). Tiny decorator-registered
functions (such as the `shared/api.py` exception handlers) sit under the size floor and in one file: they show
with `--min-nodes 20 --same-file <file>`.

### `patterns.py`: known anti-patterns that already have a shared helper

A rule engine over `scripts/audit/pattern-rules.json`. A rule has an `id`, a `language` (`python`, `ts`, `json`),
`include` globs, `exclude` globs each with a `reason` (normally the helper's own home), a `message`, the helper to
`use`, and EITHER a line `regex` (comment lines and Python docstrings skipped; `"code_only": true` also blanks
Python string literals) OR a Python AST `predicate`. Python findings are reported once per rule and function.

| Rule | Finds | Use instead |
|---|---|---|
| `dynamo-paging-loop` | `LastEvaluatedKey` outside `shared/dynamo_paging.py` | `iter_query` / `query_all` (keep a loop only for a client cursor, a time budget or an early exit) |
| `decimal-plain-copy` | `int(v) if v == v.to_integral_value() else float(v)` | `shared.dynamo_values.plain` |
| `boto3-in-function` (AST) | `boto3.client/resource` built inside a function, not cached | a module-level client or a `shared.aws` getter |
| `lazy-getter-without-warm` (AST) | a handler module with a `global`-cached getter and no `warm_at_init` | `shared.warm_init.warm_at_init(getter, …)` |
| `swallowed-exception` (AST) | a broad `except` whose body only passes, continues or returns a constant | catch the specific error, or log it |
| `inline-admin-check` | `'admins' in …` outside `shared/api.py` / `project_access.py` | `shared.api.is_admin` / `require_admin` |
| `raw-bedrock-call` | `.converse(` / `.invoke_model(` outside `shared/converse.py` (documented exclusions) | `converse` / `converse_blocks` |
| `stream-raw-bedrock-command` | `new Converse*Command(` / `new InvokeModel*Command(` outside `lambda/stream/src/bedrock/` | the stream Lambda's bedrock module |
| `ui-tofixed` | `.toFixed(` in `frontend/src` | `formatDecimal(v, lang, digits)` |
| `ui-locale-less-format` | `toLocaleString()` / `toLocaleDateString(undefined, …)` | `numberFormat` / `dateUtils` with the app language |
| `local-date-formatter` | `new Intl.DateTimeFormat(`, `toLocale{Date,Time}String(` outside `utils/dateUtils.ts` | `formatDate` / `formatDateTime` / `formatTime` / `formatCalendarDay` |
| `raw-clipboard` | `navigator.clipboard.writeText` outside `hooks/useCopyToClipboard.ts` | `useCopyToClipboard` / `useCopiedFlag` |
| `locale-raw-count` | `{{count}}` in `public/locales` | `{{count, number}}` |
| `utc-now-iso` | `datetime.now(UTC).isoformat()` outside `shared/timestamps.py` | `shared.timestamps.now_iso()` (tests freeze it with `shared.test.clock.frozen_clock` or by patching the caller's `now_iso`) |
| `ts-inline-is-record` | the plain-object guard spelled inline (`typeof x === 'object' && x !== null && !Array.isArray(x)`) | SPA `lib/typeGuards` / stream `lib/is-record` `isRecord` |
| `ts-local-request-init` | a module-local `const post / put / del / patch = (…): RequestInit =>` | `api/requestKit` `post` / `put` / `patch` / `del` |
| `locale-manual-plural` | `{{plural}}` or `file(s)` in `public/locales` (English pluralisation inside a string) | `_one` / `_other` forms |
| `ts-manual-plural` | a `plural:` option passed to `t()` | pass `count` |
| `ts-json-equality` | `JSON.stringify(a) === JSON.stringify(b)` | `lib/sameJson` |
| `py-cast` | `typing.cast(` in `lambda/` / `plugins/` code | real narrowing: `isinstance`, a checking `TypeGuard`, a pydantic model or a validated `TypedDict` |
| `noqa-reason` | a `# noqa` without a rule code, or with codes but no reason after them | `# noqa: CODE — the reason`, or fix the code |
| `shared-imports-handler` | `lambda/shared` or `plugins/_shared` importing a Lambda handler module | move what both need into the shared package |

Options: `--rule ID` (repeatable), `--include-tests`, `--min-files`, `--rules`,
`--allowlist`. To add a rule: add it to `pattern-rules.json`, add a `CASES` entry (planted hit + look-alike) in
`test_patterns.py` (a rule without one fails), run it on the real tree and triage. A whole file that legitimately
does the thing gets a rule `exclude`; one finding gets an allowlist entry.

**False-positive classes.** A regex sees text: a variable named like the API, a test double, a string naming the
call. The predicates are heuristic (a getter cached in a non-standard way). Some copies are deliberate (a package
that cannot import `shared`, a fixed-locale PDF).

### `clones_struct.py --kind function`: small whole functions that could share one home

The default run keeps a 40-node floor so statement windows stay meaningful. `--kind function` looks only at
whole functions, from 8 nodes (`--min-nodes` overrides), with literals and attribute names kept verbatim and only
local names renamed: `def _now(): stamp = datetime.now(UTC); return stamp.isoformat()` matches its renamed copy,
but two table getters reading different env vars do not. A group is reported only when one copy could serve every
site (`py_bundles`, from the synthesized app: one copy's file ships in every bundle of the others, or every copy
ships `lambda/shared`). Its own allowlist is
`allowlists/clones_struct_functions.json` (same entry shape). What it keeps: the `lambda_handler` entry points, the
assist poll routes (each registered where it is served), the engineering ports' `typing.Protocol` method stubs, the
included routers' own table-getter bindings, per-module table openers, and each feedback-board route module's own
workspace and admin gates (the tests that pin them read each module). The table getters share `shared/tables.py`
and the plugin secret wrapper `plugins/_shared/plugin_secrets.py`.

### `py_shared_constants.py`: one constant value in several modules that ship together

A module-level UPPER_SNAKE constant (literal, or `re.compile` / `frozenset` / `tuple` / `set` of one) with the
same value in two or more production modules, when one copy could serve every site (the same `py_bundles` rule).
A same-name group is always judged; a renamed group only when the value is key-shaped (a regex, a container, a
string with `#` `/` `:` `.` or a space, or ≥ 12 characters). Numbers, booleans and short strings are never judged.
Kinds: `imported-already` (a site already imports the module holding another copy), `same-name`, `renamed`. Key
`<names>::<files>`. Writer/reader key contracts (`METRIC#daily_*`, ballot rows, erasure jobs, memory import
prefixes, failure messages the logs page matches) therefore live in one `lambda/shared` home. False positives:
equal values that mean different things (`'1.0.0'`, `'USER#'` in two tables); those are allowlisted with the reason.

## Repository contracts

Strings that tie a script, a doc or a config to the code they describe, which no compiler joins.

### `stack_outputs.py`: outputs read that no stack declares

**Finds** (`read-not-declared`, key = the output key) a CloudFormation output a `*.sh`, `*.mjs`, `*.js`, `*.ts`,
`*.py`, `*.yml` or `*.md` file reads by key when no `new cdk.CfnOutput(<scope>, '<Key>'` in `voc-datalake/lib` or
`bin` declares it. `describe-stacks` answers an unknown key with nothing, so the script falls back or writes an
empty value and nothing fails. A read is a jq / JMESPath `OutputKey==…` comparison, Python `.get('OutputKey') == '…'`, or a
literal argument of a helper that compares `OutputKey` to one of its parameters (`cfn_output "$STACK" ApiEndpoint`,
`_stack_output(cf, stack, 'FeedbackTableName')`). A Python helper is also followed across files: a call through
`from <module> import <helper>` or `<module>.<helper>(…)` elsewhere reads its literal key argument, so the operator
scripts' one shared lookup (`voc-datalake/scripts/operator_common.py` `stack_output`) still has each caller's key checked.
A template-literal id (`` `InboundEmailDkimRecord${n}` ``)
declares its prefix; `contains("X")` matches any declared key containing X. There is no reverse pass: most outputs
are for operators reading the console.

### `repo_contracts.mjs`: context keys, flags, npm scripts, script files

Cheap insurance, one pass (key in brackets):

| Kind | Finds |
|---|---|
| `context-undocumented` [`context:<key>`] | a key the CDK app reads (`tryGetContext('<key>')` or a `*_CONTEXT_KEY` constant) that no doc (`docs/`, `README.md`, `CONTRIBUTING.md`, `.kiro/steering/`) names |
| `context-unread` [`context:<key>`] | a key `cdk.context.json` sets that no production TypeScript of the CDK app (`lib/`, `bin/`, `scripts/`) names |
| `flag-module-unused` [`flag:<flag>`] | a `cdk.json` feature flag for a module nothing in `lib/` / `bin/` imports (for example `cdk init` leftovers) |
| `script-missing-file` [`<package.json>::<script>`] | an npm script naming a file that does not exist, after its `cd <dir> &&` steps |
| `script-uncalled` [`<package.json>::<script>`] | an npm script no CI workflow, doc, hook, script or other npm script runs (lifecycle scripts excepted). A second spelling of a gate step drifts from the gate, and a bare `cdk deploy <Stack>` skips the API stage refresh; documented dev shortcuts (`watch`, `synth`, `diff`, `test:ui`, `i18n:validate`) are allowlisted with a reason |
| `script-file-orphan` [`<path>`] | a file under a `scripts/` directory whose name no other file mentions |

### `doc_contract.py`: what the docs claim about the tree

One pass over `docs/*.md`, `README.md`, `CONTRIBUTING.md` and `.kiro/steering/*.md` (fenced blocks skipped;
the git-ignored history notes are not read). Key `<doc>::<kind>::<target>`:

| Kind | Finds |
|---|---|
| `broken-link` | a relative link to a missing file, or a `#anchor` no heading (GitHub slug) or `<a id>` of the target has |
| `missing-path` | a backticked repo path (a `/` plus an extension, or a trailing `/`) no file or directory ends with. Docs write paths from the root, from `voc-datalake/` or from a package's `src/`, so the tail is judged. Placeholders and globs, one-word prefixes (`raw/`), build outputs, host names and lines saying the path is gone are skipped |
| `route-not-served` | a `\| VERB \| `/path` \|` table row no Powertools route and no explicit API Gateway method serves (the matcher of `called-no-route`); a `{proxy+}` row needs some route under it, and a second path in a cell may continue the first |
| `handler-list` | a doc naming at least 5 `*_handler.py` files names one `lambda/api/` lacks (`extra:`), or, naming at least three quarters of them, omits one (`missing:`) |
| `uncited-file` | a `*.md` file name no directory of the repo holds |

What stays allowlisted names files of other repositories (the KiroCrew website the design system links to, the
connected repository's agent docs, a customer repository's component files, the MCP config files in a
user's own project) and S3 key prefixes the docs write like directories.

### cdk-nag acknowledgements that acknowledge nothing (`voc-datalake/lib/nag-suppressions.test.ts`)

Not a script but a CDK test (it needs cdk-nag's rule engine in process), so it runs in `test:cdk`. It synthesizes
`bin/voc-datalake.ts` twice, the default deploy and every context-gated feature on, with `AwsSolutionsChecks`
replaced by a subclass whose `applyRule` records every finding cdk-nag 3 computes (the resource and the id,
`AwsSolutions-IAM5[<finding>]` or the bare rule) before its acknowledgement check. The acknowledgement covering a
finding is found the way cdk-nag looks: on the resource, then its ancestors, nearest first
(`lib/utils/nag-ack.ts` `acknowledgementCovering`). It fails on an unacknowledged finding, an acknowledgement
without a reason, and a declared acknowledgement that covered nothing in either synth (one shadowed by a nearer
twin covers nothing too). An acknowledgement is identified by its id and reason, so a list shared by several stacks
is judged across all of them.

Each finding is acknowledged exactly (cdk-nag has no prefix or regex form). cdk-nag 3.1.0 also takes a bare rule id
for every finding of that rule; the test refuses it, because `acknowledgementCovering` matches the exact id only.
A resource finding is written as the SAME
ARN expression the grant uses (`resourceFinding(arn)`), and `nag-ack.ts` renders it the way cdk-nag reports it
from the acknowledging stack (an own resource as `<LogicalId.Arn>`, another stack's as its export name), so no id
hardcodes a logical-id hash, an account, a region or a deployment prefix. Its sibling
`voc-datalake/lib/utils/nag-suppressions.test.ts` pins the list builders: a cross-stack grant renders through the
producer's export, each object grant and raw-bucket prefix is named exactly (never the bucket or another prefix),
the stack's own bootstrap asset bucket is named, and `acknowledgeNag` refuses a reason under 10 characters
(`MIN_REASON_LENGTH`) or an empty finding list.

**Fixed, not acknowledged.** Most findings are fixed in the infrastructure, so only what AWS or the design requires
stays acknowledged:

- `lib/utils/exact-grants.ts` rewrites CDK's grant wildcards after every stack is built: `kms:GenerateDataKey*` /
  `kms:ReEncrypt*` and the S3 `GetObject*` / `List*` / `DeleteObject*` / `GetBucket*` / `Abort*` families become
  the exact actions the code calls, and `<table>/index/*` becomes one ARN per index of that table. The
  DynamoDB-only KMS actions are allowed only through DynamoDB (`kms:ViaService`).
- `lib/utils/lambda-log-grants.ts`: no role carries `AWSLambdaBasicExecutionRole`; each function writes only its
  own log group. `lib/stacks/api-gateway-logging-role.ts` replaces `AmazonAPIGatewayPushToCloudWatchLogs` on the
  account-wide API Gateway role.
- `lib/utils/claude-model-grant.ts`: Claude models are granted in AWS's documented cross-Region shape, never with a
  Region wildcard: three parts in the default global scope (profile, in-Region model, Region-agnostic model, each
  with its conditions), the profile and the destination Regions' models under `-c inferenceScope=eu`.
- `lib/utils/unqualified-invoke.ts` (through exact-grants) drops `grantInvoke`'s `<function arn>:*` for a function
  with no version or alias; `lib/stacks/api-request-validation.ts` validates the public JSON write routes at
  API Gateway (APIG2).
- Opt-ins (`-c enableWaf=true`, `-c cognitoPlus=true`, both on with `-c performanceTier=true`) satisfy CFR2,
  APIG3 and COG8 when chosen; while off, their acknowledgement names the flag.

## In the gate

Every detector, plus the detectors' own tests and lint, is a `scripts/validate.sh` step, and
each fails the gate on exit 1 (findings) or 2 (could not run). `bash scripts/validate.sh --list` shows them as
`audit: …`.

| Step | Lane | Group | Runs on a topic branch (`validate-affected.sh`) when |
|---|---|---|---|
| `audit: py_reachability + py_env_contract + py_iam_contract + py_layers + py_sfn_errors + py_shared_constants + py_doc_refs + clones_struct.py --kind function` | audit (CI: its own job, after its own vite build; elsewhere in the test lane, right after the vite build) | `audit-py-synth` | `lambda/` outside the stream Lambda (layer requirement files included), `plugins/`, the CDK app (`lib/`, `bin/`, `cdk*.json`) change |
| `audit: py_route_callers`, `audit: py_stored_attrs` | tsc | `audit-callers` | `lambda/`, `plugins/`, the SPA, the stream Lambda or `voc-datalake/schemas/` change |
| `audit: patterns` | tsc | `audit-patterns` | `lambda/`, `plugins/`, `voc-datalake/scripts/`, the SPA (incl. locales) or the stream change |
| `audit: clones_struct.py` | tsc | `audit-clones-py` | Python in `lambda/`, `plugins/`, `voc-datalake/scripts/` or `scripts/` changes |
| `audit: py_dead_params` | tsc | `audit-clones-py` | the same |
| `audit: clones_struct.mjs` | tsc | `audit-clones-ts` | the SPA, the stream, the CDK app, or a `.mjs` / `.js` / `.ts` file under `scripts/` changes |
| `audit: stack_outputs` | tsc | `repo` | always (the `repo` group runs on every topic branch; ~1 s) |
| `audit: repo_contracts` | tsc | `repo` | always (~2 s) |
| `audit: doc_contract` | tsc | `repo` | always (~2 s) |
| `audit: ts_stale_refs`, `audit: ts_query_keys` | tsc | `audit-ts` | the SPA (mocks included), the stream or the CDK app change (a Python-only change that strands a TS comment is caught by the full gate) |
| `audit: ts_name_twins` | tsc | `audit-clones-ts` | the same as `clones_struct.mjs` |
| `audit: ts_reachability` | lint (end) | `audit-ts` | the SPA, the stream or the CDK app change |
| `audit: ts_api_callers` | tsc | `audit-ts` | the SPA, the stream or the CDK app change |
| `audit: ts_union_members` | tsc | `audit-unions` | the same, plus `lambda/` / `plugins/` (their strings produce union members) |
| `audit: ts_locale_keys` | tsc | `audit-locale` | the SPA (source or `public/locales`) changes |
| `audit: detector tests` | audit, after the synth step (some tests synth the real app) | `audit-tools` | anything in `scripts/audit/` changes (that also runs every detector) |
| `audit: detector lint (ruff + pyright)`, `audit: every detector has a step` | tsc | `audit-tools` | the same |
| `audit: ts_prop_usage`, `audit: ts_css_tokens`, `audit: ts_mock_routes` | tsc | `audit-ts` | the SPA (incl. its CSS, dev mock and `mock-coverage.json`), the stream or the CDK app change |

The synth-based detectors (the CDK contracts, and the ones that ask `py_bundles` which files ship together or read the gateway's routes) run in ONE step, one after another, so the cached synth (`.cache/audit/`) is built
once and never by two processes at the same time. The synth stages `frontend/dist`, so the step runs right after a
vite build, in the audit lane (8.00.00): on CI its own job, which runs the vite build first itself; in any other run the
lane folds into the test lane, after its vite build and before the vitest suites (so a failing suite cannot leave it
unrun, and one machine never builds `frontend/dist` twice at once). The detector tests, which read the same cache,
follow it; the slowest,
`ts_reachability`, ends the lint lane, and the rest sit in the tsc lane,
which otherwise ends minutes before the others.
`audit: every detector has a step` fails when `run-all.sh --list` finds a detector no step runs, so a new detector
joins the gate with its own step (and its group in `validate-affected.sh`). CI runs them like every other step: they
need only Node, the CDK `node_modules` and `voc-datalake/.venv` (no Docker, no AWS).

**When a step fails**, its log (`.cache/validate/logs/<run>/`, tail printed by the gate) is the detector's report.
Read each finding, then either fix it (delete the dead code, call the shared helper, merge the clone) or, when it
is deliberate, add an entry to `scripts/audit/allowlists/<tool>.json` with a `reason` that says why (see
Allowlisting above). Do not loosen a detector's thresholds or rules to pass. To reproduce one locally:
`npm run audit:code`, or the single detector (`node scripts/audit/ts_locale_keys.mjs`).
`ts_reachability.mjs` (~25–80 s) is the slowest.
