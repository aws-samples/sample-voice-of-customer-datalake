# Contributing Guidelines

Thank you for your interest in contributing to our project. Whether it's a bug report, new feature, correction, or additional
documentation, we greatly value feedback and contributions from our community.

Please read through this document before submitting any issues or pull requests to ensure we have all the necessary
information to effectively respond to your bug report or contribution.


## Reporting Bugs/Feature Requests

We welcome you to use the GitHub issue tracker to report bugs or suggest features.

When filing an issue, please check existing open, or recently closed, issues to make sure somebody else hasn't already
reported the issue. Please try to include as much information as you can. Details like these are incredibly useful:

* A reproducible test case or series of steps
* The version of our code being used
* Any modifications you've made relevant to the bug
* Anything unusual about your environment or deployment


## Contributing via Pull Requests
Contributions via pull requests are much appreciated. Before sending us a pull request, please ensure that:

1. You are working against the latest source on the *main* branch.
2. You check existing open, and recently merged, pull requests to make sure someone else hasn't addressed the problem already.
3. You open an issue to discuss any significant work - we would hate for your time to be wasted.

To send us a pull request, please:

1. Fork the repository.
2. Modify the source; please focus on the specific change you are contributing. If you also reformat all the code, it will be hard for us to focus on your change.
3. Ensure local tests pass.
4. Commit to your fork using clear commit messages.
5. Send us a pull request and fill in the description from the template
   ([.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md)): the goal in one sentence, why it matters,
   what is not a goal, what changed, backwards compatibility, the tests that ran, and the release it adds. If the
   release section in `CHANGELOG.md` has a `### Fixed` group, also add one `Proof:` line (the test that fails without
   the fix, or `not provable -- <reason>: <detail>`) and a sibling sweep (other places with the same defect, or
   `Siblings: none -- <why>`). One `Proof:` line and one sweep cover a release that bundles several fixes.
6. Pay attention to any automated CI failures reported in the pull request, and stay involved in the conversation.
   The **PR description** check (`.github/workflows/pr-description.yml`, rules and limits in
   `scripts/pr-checks/check-pr-body.mjs`) reads the description again on every edit. It checks the form only, and
   it skips drafts and Dependabot pull requests.

GitHub provides additional document on [forking a repository](https://help.github.com/articles/fork-a-repo/) and
[creating a pull request](https://help.github.com/articles/creating-a-pull-request/).


## Development setup
From the repository root (Node.js 26, 26.13 or later and below 27 (CI runs 26.13.1, pinned in `.nvmrc`; the Node Lambdas run 26.x), Python 3.12+ for the local tooling (3.12 is ruff's and pyright's target; the Lambdas run Python 3.15, and CI tests on `.python-version`, 3.15), Docker or Finch for layer builds):

```bash
npm run install:all                               # root, CDK and frontend packages
npm install --prefix voc-datalake/lambda/stream   # the AI assistant Lambda
npm ci --prefix tools/kiro-acp-bridge             # the browser bridge (validate runs its tests)
npm ci --prefix voc-datalake/frontend/e2e         # the e2e suite (validate type-checks it and runs its own checks)
npx --prefix voc-datalake/frontend/e2e playwright install chromium   # the one browser those checks use
cd voc-datalake && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt \
  -r lambda/layers/ingestion-deps/requirements.txt -r lambda/layers/processing-deps/requirements.txt \
  -r lambda/layers/signing-deps/requirements.txt -r lambda/layers/email-intake-deps/requirements.txt \
  -r lambda/layers/engineering-ci-deps/requirements.txt \
  -r lambda/layers/bedrock-sdk-deps/requirements.txt && cd ..
npm run dev                                       # frontend + local mock API with sample data
```

Every frontend API call must also have a route in the local mock (`npm run check:mock` checks it); see
[docs/deployment.md → Quality Checks](docs/deployment.md#quality-checks) for the individual scripts.


## Branches and pull requests
`main` is the only long-lived branch. Start each change from the current `main`, keep separate commits for
separate changes, and open a pull request against `main`. Pull requests are rebase-merged once CI is green, so
each commit lands on `main` as it is and `main` keeps a linear history: bring a branch up to date with
`git rebase origin/main`, not a merge commit.


## Versioning and the changelog
Every pull request that lands on `main` bumps the version once and records its changes in
[CHANGELOG.md](CHANGELOG.md), usually in its last commit: **major** for a redesign or a breaking API/stack/data
change, **minor** for new or changed behaviour, **patch** for fixes, tests, docs and tooling. Several changes in
one pull request take one bump, the highest kind among them. The changelog writes releases as `2.09.00` (minor
and patch of at least two digits: `7.100.00` follows `7.99.00`) with
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) groups (Added, Changed, Deprecated, Removed, Fixed,
Security, Upgrade notes); the three `package.json` files (root, `voc-datalake/`, `voc-datalake/frontend/`) carry
the same number in strict SemVer (`2.9.0`, via `npm version 2.9.0 --no-git-tag-version` in each directory).
`scripts/check-version.mjs`, a `validate.sh` step, fails when they disagree (each `package-lock.json` included), or
when the newest release is not above every release already in the changelog. Branches that feed a release branch
add their bullets under `[Unreleased]`, and whoever merges them cuts the release.

## Tenets

Read [TENETS.md](TENETS.md) before you design a change. Every change is checked against it: the pull request
description names the tenets it touches (`## Tenets`, `Tenets touched: <ids> | none`, checked by the PR description
check), the CDK suite fails on a new fixed monthly cost that is on by default (tenet 7), and the pre-push and Kiro
reviewers report a tenet violation as blocking.

### AI reviews in `validate.sh`

Two steps of the full gate ask YOUR coding agent to read the change since the merge base with the branch's upstream,
else `origin/main`, else `main` (`AI_REVIEW_BASE` overrides; the working tree, untracked files included; once the
branch is pushed its upstream is itself, so only unpushed work is reviewed), so their findings are fixed before the
push instead of one round per push on GitHub:

- `tenets: AI review` (`npm run validate:tenets`): does the change move the platform away from a tenet? A complete
  `VIOLATION` (a tenet id, a trigger and an outcome) fails the step; a `CONCERN` only prints.
- `commit: AI review` (`npm run validate:commit`): a review of the whole change, with its commit messages, like the
  GitHub pull request review. A complete `MUST-FIX` (a trigger and an outcome) fails the step; `SHOULD-FIX` and `NIT`
  only print.

Both live in `scripts/ai-review/review.mjs` (`--kind tenets|commit`). They use `kiro-cli` when it is installed, else
`claude` (Claude Code), with your own sign-in: no key or token lives in the repository. Neither installed, not signed
in, a timeout, no base to diff against, or CI = the step prints why and passes, so the gate runs on every machine.

- `AI_REVIEW=kiro|claude` forces one CLI (and fails when it is missing); `AI_REVIEW=off` skips both steps.
- `AI_REVIEW_MODEL=<id>` passes `--model`; `AI_REVIEW_TIMEOUT=<seconds>` (default 600) bounds a run;
  `AI_REVIEW_BASE=<ref>` diffs against another base.
- The same change is reviewed once: answers are cached in `.cache/ai-review/` (`AI_REVIEW_CACHE=0` re-runs; answers
  older than 30 days are pruned).
- The agents can only read, and only inside the repository (Kiro: `.kiro/agents/tenets-reviewer.json` and
  `commit-reviewer.json`, the read tool with `./**` allowed and nothing trusted, run on kiro-cli's V2 engine
  (`--agent-engine v2`), which keeps headless reads inside the repository; Claude Code: Read and Glob in `dontAsk`
  mode with repository-scoped allow rules, no MCP servers). Paths shaped like a secret (`.env`, `*.pem`,
  `*credentials*`, … `SECRET_PATHS` in `scripts/ai-review/lib.mjs`) are left out of the diff and named in the
  output, and the tools themselves refuse to read them (Kiro: `toolsSettings` `deniedPaths`, which V2 enforces, and
  `permissions.rules`, which V3 enforces, both generated from that list and pinned for every agent in
  `.kiro/agents` by `scripts/ai-review/agent-guard.test.mjs`; Claude Code deny rules).
- The guard test checks the agent files against a hand-written model of each kiro-cli engine, not kiro-cli itself.
  After changing the agents' rules or upgrading kiro-cli, re-probe both engines by hand: in a throwaway folder outside
  the repository (`git init`, dummy files only, never real secrets), copy an agent file, give it a prompt that calls
  the tool as asked and prints errors verbatim, and run
  `kiro-cli chat --agent <copy> --agent-engine v2|v3 --no-interactive --trust-tools= --wrap never` once per engine
  for a repository read, a `.env` read and the shell commands in question.
- The diff is treated as data. The reviewers are language models: a PASS is not proof, and two runs can differ.
  `validate-affected.sh` never runs them (groups `tenets` and `commit`).

### AI review on pull requests

The `AI review` workflow (`.github/workflows/ai-review.yml`, `scripts/ai-review/ci-review.mjs`) runs the same two
reviews on every pull request, the tenets first and then the code, and posts them as one comment. It is advisory:
the workflow sets `AI_REVIEW_ENFORCED: 'false'`, so it fails no check (`'true'` would fail it on a complete
`VIOLATION` or `MUST-FIX`).

- **Same prompts as `validate.sh`.** They are read from `main`, so a pull request cannot change the review it gets.
  The model is Claude Opus 5.5 on Amazon Bedrock (`global.anthropic.claude-opus-5-5`; the repository variable
  `AI_REVIEW_MODEL` overrides it), called directly with no tools. It sees:
  - TENETS.md and [REVIEW.md](REVIEW.md), the guide to what failure looks like in each area of the repository;
  - the pull request's title, description and comments, and the commit messages;
  - the diff, cut at 150,000 characters (the comment says so when it is cut);
  - the current text of the changed files and of the files the change names by path, within a size limit.

  What it cannot check, it reports as a `CONCERN` or a `SHOULD-FIX`.
- **Depth follows the changed paths** (`riskTier`, `scripts/ai-review/context.mjs`). A documentation-only change
  gets a short review, unless it touches TENETS.md, REVIEW.md, this file or `.kiro/`. A change to CI, the git
  hooks and the gates that enforce the tenets, the reviewers, TENETS.md or REVIEW.md, IAM and stacks, data deletion, authentication and
  access checks, or the AI-writing guard gets a deep one with a larger budget.
- **Rounds converge.** The first push gets a full review. Every later push gets a new round that:
  - reviews only the commits since the last review, with the whole diff as context. Each pass (tenets, code) resumes
    from the last commit it reviewed to the end, so a pass that failed, was cut short or gave no verdict reviews what it
    missed;
  - gives every earlier finding a status by id: **resolved** (a blocking finding only with the commit and file:line
    that fix it, checked with git: the commit must be in the pull request's history and its file must have that line
    there, `scripts/ai-review/ledger.mjs` `fixVerifier`), **answered by the author** (a reply with a reason the reviewer accepts; a blocking finding only when
    the answer names a person who commented, so answer a blocking finding in a comment, not only in the description)
    or **still open**, listed in one line and never explained again;
  - shows that recap above its new findings.

  A blocking finding still open keeps the round's verdict at BLOCK. There is no limit on rounds. A rewritten history
  (a rebase or amend) gets the whole diff again, still with the recap.
- **Nothing of the pull request runs.** The diff is read from git objects. The answer is posted verbatim in a code
  block.
- **A push that leaves the diff unchanged gets no new review.** The comment's hidden marker carries the diff's hash,
  so a rebase onto a moved `main` with the same change costs nothing.
- **When it skips:** pull requests from forks (they get no credentials), drafts and Dependabot. It also skips when
  the repository has no `AI_REVIEW_ROLE_ARN` secret, so a fork of this sample stays green.
- **Where it runs.** The AWS role it uses is development tooling, deployed on its own and never with the platform:
  [tools/ai-review-ci/README.md](tools/ai-review-ci/README.md).

### Running part of the gate

| Command | Runs |
|---|---|
| `npm run validate` | every step (the release gate, once per release) |
| `npm run validate:affected` | only the steps for the paths you changed (`scripts/validate-affected.sh`) |
| `npm run validate:failed` | only the steps that did not pass in the last run (`validate.sh --failed`: FAIL, stopped or not-run), in incremental mode (below); repeat until it says nothing is left |
| `bash scripts/validate.sh --incremental` | every step, in incremental mode (below): a local shortcut while iterating, never the gate |
| `npm run validate:test` | the four test suites (pytest, frontend, CDK, stream vitest) |
| `npm run validate:tenets`, `npm run validate:commit` | one AI review |

`--failed` reads the newest run, so a narrower run in between (say `npm run validate:test`) hides the failures of the
full run before it. It also trusts that a fix did not break a step that already passed; the full run before the push
is still the gate.

#### Incremental mode (`--failed`, `--incremental`; local only)
Agents and topic branches iterate with these instead of re-running whole suites. In incremental mode:
- **Failed tests first.** The `pytest` step (and each pytest shard, `py1` / `py2`) re-runs only the node ids that
  failed in the last run (its junit reports in that run's log folder), with `-n 2`, untraced; the three vitest suites
  re-run their failed test files (vitest's own JSON report). If any still fails, the step fails there, without running
  anything else. Under `--failed`, a step whose last failure was no failed test (the coverage gate, a collection or
  setup error) runs in full.
- **Then only what a change reaches.** Each test step compares the tree now with the tree it last passed on (recorded
  per worktree in `.cache/validate/incremental/`: every tracked and untracked, not ignored file's blob hash) and runs
  only the tests the changed files reach: for pytest, `scripts/lib/pytest_select.py` (a static import graph of every
  Python file under `voc-datalake/`, with the conftest and `__init__.py` files above each test, module names in
  strings such as `patch()` targets, and tests that name a changed data file); for vitest, `vitest related` on the
  changed sources plus the test files that name a changed non-code file. A setting every test reads (`pytest.ini`,
  the requirements, a suite's config, `package.json`, a lockfile, a setup file) or no recorded green run runs the full
  step. These runs are untraced: their coverage gates are not judged, and the full run's coverage data under
  `.cache/coverage` is left as it was. Each step's line says what ran (`ok pytest (41s) — incremental — <N> of <M>
  tests, coverage gate not judged`, M the count of the last full run), and the run ends with `validate: incremental:
  run the full gate (CI does) before merging`.
- **Shards.** After a failed shard, `--failed` re-runs that shard (failed tests first, then the affected ones), and the
  combine judges coverage only when both shards' data is of the tree now (otherwise it says "not judged"). After the
  combine itself failed (its coverage gate), both shards re-run in full, as before.
- **Unchanged slow steps are skipped.** CodeQL (its inputs: the Python and JS/TS family sources, its config, its
  accepted-findings list and the CLI's path), the audit synth and the detector tests (their inputs: the whole tree) are
  reported `skipped (unchanged since <run>)` while their inputs are as on their last green run; a changed input reruns
  them. `--failed` counts a skipped step as passed.

A run without these flags runs every step exactly as defined, and CI never records state or reads it. Locally a full
run also records the trees its test and slow steps passed on, the pytest junit reports and the vitest suites' JSON
reports (`--reporter=default --reporter=json`, the console output unchanged); those are what the next incremental run
reads. The selection is conservative but static: a test that reads a file through a path it builds from variables, or
a subprocess, can be missed, which is why the full gate (and CI) runs every test and judges every coverage gate.

## Workspaces

One deployment holds many workspaces (docs/multi-workspace.md). A member of one workspace must never read or change
another's data, so three checks hold every change to that rule. Keep them green; never weaken them to make a change
pass.

**Every API route is classified.** `voc-datalake/lambda/api/test/test_cross_workspace_routes.py` reads every
`@app.get/post/put/patch/delete` route of every `lambda/api/*_handler.py` and `shared/*_routes.py`, and each one must
be named in exactly one of three tables:

- **Workspace-scoped**: the keys of `CASES` in `lambda/api/test/cross_workspace_worlds.py`. The route acts in the
  workspace `X-Workspace-Id` names, and it resolves that workspace (`resolve_workspace`, `lambda/shared/workspace.py`)
  before it can read, write or answer. The suite checks this in the code. Each route has a two-workspace case that
  names every id its request carries (path, body, query) in workspace A, in workspace B and in neither. From it the
  suite checks that:
  - B's workspace id in the header answers the same 404 as a workspace that does not exist, and changes nothing;
  - B's ids under A's header are refused exactly as ids that exist nowhere, and change nothing;
  - with no header the route answers the 400 of `shared/workspace.py` and changes nothing, unless its case says why
    it keeps the deployment's row for a request that names no workspace;
  - the same request inside A works, and B's ids work inside B for B's admin, so the refusals come from the isolation;
  - no answer to A's member holds anything of B's.

  A route anywhere in `lambda/` that reaches `resolve_workspace` through helpers in any module must be in this table.
- **Outside a workspace by design**: `BY_DESIGN`, each route with its reason (the caller's own workspaces or tokens,
  the platform console, the public OAuth endpoints, the users API's accounts, and the public routes a routing row
  places: a form, a ballot, a review link, an unsubscribe).
- **Behind the projects switch**: `lambda/api/test/cross_workspace_pending.py` (`BEHIND_THE_SWITCH`), the routes that
  resolve the workspace only through the projects seam, which is on in a deployment born with
  `-c workspacesNative=true`. Their two-workspace cases with it on are proven in
  `lambda/api/test/test_cross_workspace_switch_on.py`; the switch is the only reason a route is listed there.

A new route fails the suite until it is classified, and so does a table entry for a route that no longer exists. The
list behind the switch only shrinks: a change that makes a route resolve the workspace with the switch off removes it
from `cross_workspace_pending.py` and adds its case to `CASES` in the same change. A route listed there that already
resolves the workspace fails too.

**Data keys go through the workspace layer.** `voc-datalake/lambda/shared/test/test_ws_raw_access.py` parses every
production module under `lambda/` and `plugins/` and counts each raw access: a table or bucket call made without
`lambda/shared/ws_repo.py`, a key that starts a data partition or an object path without the workspace prefix
(`'SOURCE#…'`, `'raw/'`), a low-level client, a batch or transaction call outside the layer's own view. The counts per
module, in `ALLOWED`, must match exactly. Write new data access through `ws_repo.py` (`WS#{ws}#…` keys, `ws/{ws}/…`
objects). Don't raise a count. A request's workspace comes from its resolved membership, never from a field, a path
or a cursor the client sent.

**The address of another workspace shows not-found.** The e2e spec
`voc-datalake/frontend/e2e/tests/cross-workspace.spec.ts` runs against the dev mock's two fictional workspaces, as a
member of one of them. It opens the other's `/workspace/{slug}/members` and expects "Workspace not found", with no app
rendered. It runs with the dev-mock e2e suite (`bash scripts/validate.sh --only e2e-mock`).

```bash
(cd voc-datalake && bash ../scripts/pinned.sh pytest -q lambda/api/test/test_cross_workspace_routes.py \
  lambda/shared/test/test_ws_raw_access.py)
```

## Quality gates
`npm run validate` (`scripts/validate.sh`) runs every gate: ruff, vulture (dead code), pyright (and a second pass
over production code that refuses another module's private names), checks that every pytest test asserts and that a
test bounding its own running time is marked `timing`, the orchestration templates' validation
(`python -m engineering.orchestration validate`), tsc for each TypeScript program (all with `noUncheckedIndexedAccess`, specs included), ESLint in
each package (`voc-datalake/`, `frontend/`, `lambda/stream/`, sharing `eslint-rules/quality-gates.mjs`; specs linted
too, and `eslint-rules/` itself linted under the same rules), knip (default and `--production --strict`), jscpd over code and tests, the i18n audit (`npm run check:i18n` on its own: no missing, extra or empty locale keys, every source key in English; it is read-only, while the frontend's `i18n:validate` also runs `i18next-cli extract`, which rewrites the locale files), a gitleaks scan of the
working tree (`scripts/gitleaks-tree.sh`; install gitleaks 8.30+, e.g. `brew install gitleaks`), CodeQL's
security-and-quality queries over JS/TS and Python with zero errors and warnings (`scripts/codeql.sh`; install the
CLI with `brew install codeql`; about 5 minutes; skipped on GitHub Actions, where code scanning runs the same
analysis on every PR), the code-audit detectors in `scripts/audit/` (dead code, renamed clones and re-implemented
helpers; one `audit: …` step each, plus their own tests and lint: [docs/code-audit.md](docs/code-audit.md#in-the-gate)),
pytest and vitest with a per-file coverage floor and a shrink-only baseline ([docs/coverage-gate.md](docs/coverage-gate.md)),
the e2e suite's own offline checks (`playwright.unit.config.ts`), the `tools/kiro-acp-bridge` tests,
and actionlint + zizmor over `.github/workflows` (`scripts/actions-lint.sh`; install both, e.g. `brew install actionlint zizmor`).
CI (`.github/workflows/quality-gates.yml`) runs that script and nothing else. Each gate allows zero findings.
Outside `validate.sh`, pull requests also get the license gate (`dependency-review.yml`), the raw-event logging
guard (`no-event-logging-guard.yml`) and, when they change a lockfile, manifest or requirements file, the dependency
vulnerability audit (`dependency-audit.yml`, also weekly); Dependabot PRs
need a release bump before they merge ([docs/dependencies.md](docs/dependencies.md)). Before starting a feature
(and at least once a week), run `npm run deps:freshness`: it lists every dependency, Lambda runtime, toolchain and workflow pin
behind its newest release, so the work starts from current versions.

### When to run what
- **Topic branches: the affected gates only.** `bash scripts/validate-affected.sh [<base>]`
  (base defaults to `origin/main`) maps the changed paths (committed, uncommitted and untracked) to the steps that
  matter for them, and `--explain` prints that mapping without running anything. While iterating, run the single
  tool you need (`ruff check <files>`, `pytest <test files>`, `npx vitest run <spec>`); on a shared big machine every
  pytest, vitest or eslint run by hand goes through `bash scripts/pinned.sh` (see "On a big machine" below).
- **The release branch: the full `scripts/validate.sh`, once, just before it is pushed for its pull request**
  (after any topic branches are merged into it). It is the backstop for anything the affected mapping misses, so
  it is never skipped; CI runs it again on the pull request.

### How validate.sh runs
`validate.sh` knows eleven lanes (`--lane` takes any of them): `py`, `py1`, `py2`, `pycov`, `tsc`, `lint`, `test`,
`audit`, `web`, `sec` and `e2e`. A plain run takes six, in parallel: `py` (pytest with pytest-xdist, alone: the gate's
longest step), `tsc` (type checks, knip, small node checks, the tenets AI review, most code-audit detectors), `lint`
(the Python static checks first: ruff, vulture, pyright and the test checks; then ESLint on worker threads,
`--concurrency $VALIDATE_ESLINT_CONCURRENCY`: half the CPUs, at most 8, jscpd, gitleaks, actionlint + zizmor, the
commit AI review, `ts_reachability`), `test` (vite build, then the CDK and stream vitest suites, with the `audit`
lane's steps folded in after the build), `web` (the frontend vitest suite and the e2e suite's own checks), `sec`
(CodeQL). The `audit` lane (the synth-based audit detectors and their tests) runs on its own only when named without
`test` (`--lane audit`, as CI does), and then runs the vite build first itself; any other run folds it into the `test`
lane, so one machine never builds `frontend/dist` twice at once. The `e2e` lane runs only when named and never in CI:
the dev-mock e2e run (`--only e2e-mock`; three shards side by side by default, about 6 GB of memory,
`MOCK_E2E_SHARDS=1` runs one in about 2.5 GB) and the
assistant evals on their recorded models (`--only evals`). CI runs `py1`, `py2`, `tsc`, `lint`, `test`, `audit`,
`web` and `pycov` each as its own job on its own runner (`--lane <name>`; the repository's CodeQL code scanning stands
in for `sec`), the `py` lane as CI's split of it: lanes `py1` and `py2` run the Python suite's two shards at once (`scripts/pytest-suite.sh`, shard 1 = the test
modules under `lambda/api/` and `lambda/jobs/` but `lambda/jobs/retention/` and `lambda/jobs/workspace_delete/`, shard 2
= every other, balanced by measured time), and `pycov` combines their coverage data and
runs the per-file coverage gate on it ([docs/coverage-gate.md](docs/coverage-gate.md)). These three lanes run only
when named (`--lane py1,py2,pycov` runs them one after another, as CI's jobs would); any other run keeps the one
`pytest` step. A final `scripts/validate.sh` job is green only when every lane is. The first failing step stops the other lanes and its log tail is printed; every run ends with a table
of each step's status and duration, and every step's full log is in `.cache/validate/logs/<run>/`. Options:
`--serial` (one step after another), `--keep-going` (let the other lanes finish after a failure), `--only <groups>`,
`--lane <lanes>` (only those lanes' steps, as one CI job runs them), `--list`, `--pytest-first` (pytest alone, then the
other lanes, see [docs/coverage-gate.md](docs/coverage-gate.md#tests-that-assert-a-time-budget)), `--dry-run` (every
command a no-op, to test the runner). `VALIDATE_PYTEST_WORKERS` sets the pytest-xdist worker count (default: CPUs − 4,
at least 2, at most 32).

#### On a big machine: the pool and the caches in RAM
A build machine with many cores and a lot of RAM sets one line in its shell profile, `export VOC_VALIDATE_JOBS=32`
(a laptop and CI leave it unset and keep the lanes above). Then `npm run validate` runs every step as a job of its
own, up to that many at once, the longest chain first (by the last run's step timings), and keeps the only orders
the lanes kept: the vite build before the audit synth and the CDK suite (both stage `frontend/dist`), the synth before
the detector tests (they read its cache). The steps, their commands, the report and the exit code are the same; the
first failure stops the run and is named (`--keep-going` runs every step whose prerequisites passed). CodeQL's two
languages run side by side. With the pool, when `/dev/shm` exists, the rebuildable caches (`.cache/codeql`,
`.cache/coverage`, `.cache/audit`, `.cache/validate/tsc`) move to `/dev/shm/voc-validate-<uid>/<tree>/` with links at
their old paths, and every step's `TMPDIR` (the CDK synths' asset staging, pytest's `tmp_path`) is a folder of the
run's own there, removed when it ends (`scripts/validate-ram.sh`; `VOC_VALIDATE_RAM=<absolute dir>` picks another
folder, `off` leaves the caches where they are). Only folders this user made and nobody else can open are used.
With the pool the CDK suite and the detector tests run on more workers (CPUs / 6 and CPUs / 12), pytest on CPUs / 2
(at most 32) and each CodeQL language on CPUs / 4 threads (at most 16), unless set by hand. The step logs stay on disk, so `--failed` works after a reboot. After a reboot `/dev/shm`
is empty: the next run makes the folders again and runs cold (CodeQL's databases and the audit synth are rebuilt),
nothing to do by hand. To put a cache back on disk, remove its link (`rm .cache/codeql`); the next run without RAM
makes it a plain folder. Measured on a 192-core machine that other work kept busy: the lanes 498-534 s, the pool
257-310 s, both green on the same tree. The banner says which mode ran (`validate: pool of 32 jobs, …, caches and TMPDIR in RAM (…)`).

A machine shared with other work keeps the gate to its share. `validate.sh` counts the CPUs it may run
on with `nproc` (taskset's affinity counts; `getconf` would count every core of the machine), caps pytest-xdist at 32
workers in both modes (`VALIDATE_PYTEST_WORKERS` still overrides), runs eslint on half the CPUs, at most 8 worker
threads (`VALIDATE_ESLINT_CONCURRENCY`, not `--concurrency auto`, which takes half of every core) and CodeQL on at most
16 threads a language (`CODEQL_THREADS` overrides); the frontend's and the stream Lambda's vitest cap themselves at 32
workers, and jscpd runs on one. The CodeQL step runs under `scripts/suite-lock.sh codeql` (one CodeQL run at a time on
the machine; the waiters start in turn; `bash scripts/suite-lock.sh <name> -- <command…>` does the same for any suite) and, before it starts, waits while the machine's 5-minute load average (the
second field of `/proc/loadavg`, or `sysctl -n vm.loadavg` on macOS) is at or over `VOC_CODEQL_MAX_LOAD` (default
0.85 x the machine's online CPUs, `getconf _NPROCESSORS_ONLN`: the load is the whole machine's, so never the CPUs the
run is pinned to): it prints one line saying so, checks every 30 s, and after `VOC_CODEQL_MAX_WAIT` minutes (60) starts
anyway with a warning (`scripts/lib/load-wait.sh`). In CI it does not wait. On a machine of more than one NUMA node (`/sys/devices/system/node/node1` exists) a run not already pinned re-runs
itself under `taskset -c <node 0's cpulist>` (`VALIDATE_PINNED=1` marks the re-run; a caller's own `taskset` that
leaves fewer CPUs than the machine has counts as pinned), so the gate shares node 0's CPUs and leaves the other nodes'
to the machine's other work (its memory is not bound to node 0); CI (`GITHUB_ACTIONS`) and a machine without `taskset` never re-run. A laptop and CI (one node, fewer than 32 CPUs) keep their worker counts but for small differences
(eslint on a small package, the stream suite's vitest), with the same results.

Every test or lint run by hand on such a machine goes through `bash scripts/pinned.sh <command…>`, run from the folder
the command itself runs in (a restricted shell that refuses a `taskset` or `VAR=value` prefix on a command line
accepts this). It pins the command to node 0 exactly when `validate.sh` would pin itself (the rule lives in one place,
`scripts/lib/pin.sh`, which both source), exports `PYTEST_XDIST_AUTO_NUM_WORKERS=32` (`-n auto` means 32),
`VALIDATE_ESLINT_CONCURRENCY=8` and `CODEQL_THREADS=16` (a caller's own whole number from 1 to the cap is kept),
lowers a pytest `-n`/`--numprocesses` above 32 to 32 and an eslint `--concurrency` above 8 (or `auto`) to 8, saying so
on stderr, and passes the exit code through:

```bash
(cd voc-datalake && bash ../scripts/pinned.sh pytest -q lambda/api/test/test_example.py)      # one pytest file (pytest.ini's paths)
(cd voc-datalake/frontend && bash ../../scripts/pinned.sh npx vitest run src/example.test.ts)  # one vitest file
(cd voc-datalake && bash ../scripts/pinned.sh npx eslint lib/example.ts --concurrency 8)        # eslint
```

Run one Python suite at a time on the machine, across every session and worktree: a second full pytest run beside the
first only doubles the contention. A command run through `pinned.sh` whose first word is `python`, `python3` or
`pytest` (run as `<python> -m pytest`) uses `PYTHON_BIN` when set, else the interpreter `validate.sh` takes, in this
order: the tree's own `voc-datalake/.venv`; else,
in a git worktree that has none, the main checkout's `voc-datalake/.venv` (found through `git rev-parse
--git-common-dir`, only when the tree is its own git top level); else `python3` on `PATH`; stderr names it when it is
not the tree's own. `pinned.sh` puts the interpreter's folder first on `PATH` (the venv's ruff, vulture, pyright) only
when it is an absolute path inside a `.venv/bin`. So a worktree needs no
venv of its own, and `validate.sh`'s Python steps do not fall back to the system Python there.

pytest runs in several processes in any order, so a test must not depend on another test having run or on a
fixed path; tests that must share one process are marked `@pytest.mark.xdist_group('<name>')`. Parametrize ids
must be the same in every process (no random values in an id: pass `ids=`). An order audit, on demand (not a gate,
and not installed in `.venv`, because installed it reorders every pytest run):
`uv pip install --target /tmp/pytest-randomly pytest-randomly==5.0.0 --no-deps`, then from `voc-datalake/`
`PYTHONPATH=/tmp/pytest-randomly .venv/bin/python -m pytest -o addopts= -p randomly -n 8` (the seed is printed;
replay that order with the same command plus `--randomly-seed=<seed>`).

A new gate that arrives with existing findings can be pended while its findings are fixed: list it in a
`PENDING_*` map of the package's `eslint.config` (or the matching ruff configuration), count it in
`scripts/quality-baseline.sh`, and move it into `validate.sh` in the change that brings it to zero. The list only
shrinks:

- Never add a pending entry, raise a limit (complexity 12, depth 3, 400 lines (750 in a spec), 4 expects, 0 clones,
  vulture 60 %),
  or add a suppression comment (`eslint-disable`, `@ts-ignore`, blanket `# noqa`, `# type: ignore`). Fix the code
  or make the type tell the truth.
- Export only what another module imports. A function or export that only a test uses is dead.
- Before merging, run `npm run mutation:report -- origin/main` and resolve every survivor it prints: kill it with
  a test, delete the statement it proves has no effect, or mark it equivalent with the reason.

### Code audit (in the gate)
`npm run audit:code` (`scripts/audit/run-all.sh`) runs the detectors in `scripts/audit/`: renamed and near clones
that jscpd misses, re-implementations of helpers the platform already has, and the dead-code detectors. Each is also
a `scripts/validate.sh` step (`validate-affected.sh` picks the ones whose inputs changed), so a new finding fails
the gate: fix it, or allowlist it in `scripts/audit/allowlists/<tool>.json` with a reason. `npm run test:audit` runs
their own tests and `npm run lint:audit` lints them (both gate steps too). See [docs/code-audit.md](docs/code-audit.md).

### Code the SPA shares with the stream Lambda
The assistant's wire contract, plan contract and several approval-card bounds live once, in the stream Lambda
(`voc-datalake/lambda/stream/src`). The SPA imports them through the `@stream/*` alias
(`voc-datalake/frontend/streamSource.ts`, with `zod` deduplicated so the bundle keeps one copy) instead of keeping a
mirrored copy pinned by a lockstep test. Those modules run in the browser, so the `browser-safe` block of
`lambda/stream/eslint.config.js` (`BROWSER_SAFE_FILES`) forbids Node built-ins, `@aws-sdk/*` and `@smithy/*` in them,
type-only imports included (the SPA type-checks them with only its own `node_modules`; `zod` is mapped to the SPA's
copy), and `lambda/stream/src/browser-safe.test.ts` fails when the SPA imports a stream module,
or a listed module imports a stream file, that the list does not name. When the SPA needs something the stream
module does not have (its own message, an SPA-only builder), put it in a small SPA module next to its users.

### Optional: AI review before push
`scripts/git-hooks/pre-push` reviews the diff you are pushing with three Kiro CLI agents (`.kiro/agents/`), run in
parallel on each chunk of the diff:

- `security-reviewer` checks the boundaries this platform has (per-resource authorization, public routes, MCP tokens,
  SSRF, PII, IAM) and also a tightening that would refuse a legitimate operation. A CRITICAL finding blocks the push.
- `quality-reviewer` checks logic, edge cases, contracts, error handling and missing tests for the behaviour that
  changed, not what `scripts/validate.sh` already enforces. A BLOCKING finding blocks the push.
- `first-principles-reviewer` asks whether each thing the diff adds needs to exist, already exists, or fixes only a
  symptom, and suggests deletions only. It is advisory: it never blocks.

A finding blocks only when it names a concrete trigger and an observable outcome. Warnings, missing tests, or a
review that did not finish ask before pushing (and block without a terminal). The hook skips itself when `kiro-cli`
is not installed, or with `SKIP_AI_REVIEW=1`. Git does not run it until you install it in your clone:
`cp scripts/git-hooks/pre-push .git/hooks/pre-push && chmod +x .git/hooks/pre-push`. Its parsing of the agents'
output is tested by `node --test scripts/git-hooks/pre-push.test.mjs`.

### Review gate before commit
The rule for every commit is the review gate, in this order (the pre-commit hook below enforces the record of it once
installed):

1. The deterministic gate is green for the change: `scripts/validate-affected.sh` for the touched groups (and the
   single tools you need while the rounds go on). The full `npm run validate` (`scripts/validate.sh`) runs once per
   release, on the release branch just before it is pushed for its pull request ([When to run what](#when-to-run-what);
   `.kiro/steering/deployment.md` → Quality Checks), not before every commit or push.
2. At most three review rounds, each on exactly the change about to be committed: `AI_REVIEW_CACHE=0 npm run
   validate:tenets`, `AI_REVIEW_CACHE=0 npm run validate:commit`, and the `security-reviewer`, `quality-reviewer` and
   `first-principles-reviewer` agents (`.kiro/agents/`). Every blocking finding is fixed (or rejected with a reason);
   a round with no blocking finding ends the loop. The two `validate:` reviews read the working tree (unstaged and
   untracked files included) against the merge base, so stage the whole change first and leave nothing else in the
   working tree. A review that printed `skipped:` (a timeout, no CLI, no base to diff against) did not run, even
   though it exited 0: rerun it before its round counts. If the third round still has a blocking finding, there is
   no GO for this change: split or rework it and start the gate again at round 1.
3. One fresh agent, which took no part in the rounds, answers GO or NO-GO. Only a GO is committed; after a NO-GO,
   rework the change and start again at round 1.
4. The GO is recorded: write the record as JSON outside the working tree (or in an ignored path) and run `node
   scripts/ai-review/gate.mjs record --file <record.json>`. `record` refuses while the working tree differs from the
   index: an unstaged change to a tracked file (`git diff --quiet` fails) or an untracked file that is not ignored
   (`git ls-files --others --exclude-standard` lists it). So the tree the reviews read is the tree that is committed.

The record is `{ tree, rounds: [{ round, reviews: [{ reviewer, findings: [{ id, severity, summary,
outcome, note }] }] }], go: { verdict, reasons }, recordedAt? }`: `tree` is `git write-tree` of the index (what is
staged), `reviewer` one of `tenets`, `commit`, `security`, `quality`, `first-principles` (each exactly once per
round), `severity` one of `blocking`, `should-fix`, `nit`, `outcome` one of `fixed`, `rejected`, `deferred`.
`record` refuses it unless the verdict is GO with its reasons, there are one to three rounds numbered in order, every
round but the last had a blocking finding and the last has none, no blocking finding is deferred, a rejected one has a
note, `tree` is the tree staged now and the working tree is the index. It always records the staged tree (it takes no
`--tree`). It keeps the record in `.cache/ai-review/gate/<tree>.json` (ignored by git; `recordedAt` is filled in when
absent). `gate.mjs check` exits 0 when the staged tree has a GO record and 1 with what to do when it has none;
`gate.mjs show` prints the record and the line for the commit message (`review gate: 2 rounds, GO`); both
take `--tree <hash>` to look at another tree's record. Stage anything after the record and the tree changes: review that change and record again.

`scripts/git-hooks/pre-commit` calls `gate.mjs`'s `main(['check'])` (with `NODE_OPTIONS` unset) and lets the commit
through only when it answers 0: a gate that exits without answering, a missing node or a missing `gate.mjs` is a
refusal. It judges the index git commits, so `git commit -a` with changes that were not staged at review time is
refused. No environment variable skips it; only git's own `git commit --no-verify` does. Git does not run it until
you install it in your clone, into `core.hooksPath` when that is set, else the clone's hooks directory (run from the
top level, where a relative `core.hooksPath` is resolved):

```bash
hooks=$(git config core.hooksPath || git rev-parse --git-path hooks)
cp scripts/git-hooks/pre-commit "$hooks/pre-commit" && chmod +x "$hooks/pre-commit"
```

The hooks directory belongs to the clone and is shared by all its worktrees, so the hook then checks every commit in
every worktree and on every branch, as intended: a branch whose checkout has no `scripts/ai-review/gate.mjs` is refused
(fail closed). Tested by `node --test scripts/ai-review/gate.test.mjs scripts/git-hooks/pre-commit.test.mjs` (both
are `validate.sh` steps).

The record is written by you or your agent and lives only on your machine: the gate checks its shape and that it names
the staged tree, not that the reviews it lists ran or found what it says. The hook runs the `gate.mjs` of the
checked-out tree, so a local edit to that file changes the check. CI does not see any of it.


## Finding contributions to work on
Looking at the existing issues is a great way to find something to contribute on. As our projects, by default, use the default GitHub issue labels (enhancement/bug/duplicate/help wanted/invalid/question/wontfix), looking at any 'help wanted' issues is a great place to start.


## Code of Conduct
This project has adopted the [Amazon Open Source Code of Conduct](https://aws.github.io/code-of-conduct).
For more information see the [Code of Conduct FAQ](https://aws.github.io/code-of-conduct-faq) or contact
opensource-codeofconduct@amazon.com with any additional questions or comments.


## Security issue notifications
If you discover a potential security issue in this project we ask that you notify AWS/Amazon Security via our [vulnerability reporting page](http://aws.amazon.com/security/vulnerability-reporting/). Please do **not** create a public github issue.


## Licensing

See the [LICENSE](LICENSE) file for our project's licensing. We will ask you to confirm the licensing of your contribution.
