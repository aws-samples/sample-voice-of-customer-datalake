# Dependencies: updates, licenses, vulnerabilities

Four automated controls keep the dependency trees current and reviewable, and one report shows how far behind
the newest releases everything is. This page says what each one does, what makes it fail, and what to do when
it does.

| Control | Where | Runs | Fails on |
|---|---|---|---|
| Version updates | `.github/dependabot.yml` | Weekly (Monday 06:00 UTC) | Never; it opens pull requests |
| License gate | `.github/workflows/dependency-review.yml` + `.github/dependency-review-config.yml` | Every pull request | A changed dependency whose license is not allowed |
| Vulnerability audit | `.github/workflows/dependency-audit.yml` + `scripts/dependency-audit.mjs` | Pull requests touching dependencies, weekly, by hand | A known advisory above the bar (below) |
| Scheduled failure watch | `.github/workflows/scheduled-failure-watch.yml` + `scripts/scheduled-failure-watch.mjs` | After each scheduled run | Never; it opens and closes an issue |
| Freshness check | `scripts/dependency-freshness.mjs` (`npm run deps:freshness`) | By hand: weekly, and before starting a feature | Never by default (`--fail-on` makes it) |

Dependabot security alerts (repository setting) and CodeQL stay on; these controls add to them.
Every third-party action in `.github/workflows/` is pinned to a full commit SHA with a `# vX.Y.Z` comment,
and Dependabot updates both.

## Version updates (Dependabot)

Dependabot covers GitHub Actions, the six npm lockfiles (repo root, `voc-datalake/`, `voc-datalake/frontend/`,
`voc-datalake/frontend/e2e/`, `voc-datalake/lambda/stream/`, `tools/kiro-acp-bridge/`) and the Python
requirements files: `voc-datalake/requirements-dev.txt`, the six `voc-datalake/lambda/layers/*/requirements.txt`
(`bedrock-sdk-deps`, `email-intake-deps`, `engineering-ci-deps`, `ingestion-deps`, `processing-deps`, `signing-deps`)
and the engineering images' code knowledge base pins
(`voc-datalake/templates/orchestration/images/common/kb/requirements.txt`).

- One pull request per directory carries every minor and patch update together.
- **Major updates are not proposed** (`ignore: update-types: version-update:semver-major` on every ecosystem).
  A major changes an API or a default, so it is a deliberate upgrade: one major at a time, on its own branch,
  with the upstream release notes read and the full `bash scripts/validate.sh` run. Security updates still
  arrive, majors included: the ignore rule's `update-types` applies to version updates only. To see which
  majors are available, run `npm outdated` in a package directory or `pip list --outdated` in `voc-datalake/`.
- **Cooldown of 7 days**: a release is proposed only once it is a week old, so a malicious or broken release
  that is pulled within days never reaches a lockfile. Security updates are not delayed.

### Held updates

A minor or patch release that cannot be installed is held by its own `ignore` rule in
`.github/dependabot.yml`, with the reason and the change that lifts it. Otherwise Dependabot reopens the
same failing grouped pull request every week.

None today. When a rule is added, list it here as `| Package | Held from | Why | Lift it with |`.

Exact pins worth knowing (not holds; Dependabot still proposes their minor and patch releases):

- `mutmut` (`requirements-dev.txt`) is pinned exactly: `voc-datalake/scripts/mutate-python.sh` drives mutmut 3 through
  `voc-datalake/scripts/mutmut_run.py`, which feeds the `--patch` / `--lines` spans to mutmut's own line filter through its
  internals (`mutmut.__main__.gather_coverage`). Re-run the script on one module before accepting a new release.
- `pypdf` (`voc-datalake/lambda/layers/signing-deps/requirements.txt`, BSD-3-Clause) is pinned exactly: it
  reads files people upload to the Documents Library ([documents-library.md](documents-library.md)), so a release is
  taken deliberately, its changelog's security entries read (most are hardenings against crafted PDFs), and
  `lambda/shared/test/test_library_extract.py` run on it. It sits in the projects API's own layer (VocApiStack has no
  room for another); `lib/utils/dependency-layers.test.ts` pins that layer's two requirements.
- `ws` (`voc-datalake/lambda/stream/package.json`, MIT, with `@types/ws` as a development dependency) is
  pinned exactly. **Approved by the owner on 2026-11-22**: the voice relay's WebSocket server on AgentCore Runtime's
  `/ws` ([voice-personas.md](voice-personas.md#security-review)), in place of a hand-written RFC 6455 server. It has no
  dependencies; its two optional native add-ons, `bufferutil` and `utf-8-validate`, are never installed and are
  external to the esbuild bundle (`lib/stacks/voice-relay.ts`), so ws runs its JavaScript fallbacks. It parses frames
  from the network, so a release is taken deliberately: read its changelog, then run the relay's specs
  (`src/voice/*.test.ts` in the stream package) and `lib/stacks/voice-relay.test.ts`, which runs the built `relay.js`.
- `tree-sitter` and its 15 grammar wheels (`voc-datalake/templates/orchestration/images/common/kb/requirements.txt`,
  all MIT) are pinned exactly, each with the sha256 of every wheel the targets take (the binding for CPython 3.15:
  since 8.00.00 the harness's own Python in every engineering image, `/opt/voc/python`, and the dev venv and CI; the
  cp311 and cp312 hashes went with the images' system python3; each grammar once per platform, abi3; manylinux aarch64
  and x86_64, macOS arm64), installed wheels-only with
  `--require-hashes --no-deps` into the engineering images (`install-kb.sh`); `requirements-dev.txt` holds the same
  pins (`lambda/engineering/runtime/test/test_engineering_kb_images.py` holds the two files equal). **Approved by the owner on 2026-11-26** (the binding
  and the grammars), with the owner's rule of 2026-11-28 for the versions: the newest release that ships a wheel for
  every target and is past the 7-day cooldown. The code knowledge base's indexer parses untrusted code with them (run as `code`, without
  network, in every run's coordinator step `kb_build`: [code-knowledge-base.md](code-knowledge-base.md#in-a-run)), so a release is taken deliberately: read its changelog, update the three hash lists, run
  `lambda/engineering/codekb/test` and the images' `kb.py check` (each grammar loads with the binding and parses), and
  rebuild the four images.
- `@aws-sdk/client-ssm` (`voc-datalake/package.json`, Apache-2.0) is pinned exactly at
  3.1192.0 (published 2026-12-16, the newest stable release past the 7-day cooldown on 2026-12-23). **Approved by
  the owner on 2026-12-05**: one of the CDK app's AWS calls at synth, SSM GetParameter of the projects' switch's
  deployed record (`lib/utils/deployed-record-read.ts`; docs/deployment.md, the `workspacesNative` row), in place of
  a CDK context lookup, whose cache went stale. A runtime dependency, beside `aws-cdk-lib`: `bin/` imports it when
  the app runs.
- `@aws-sdk/client-cloudformation` (`voc-datalake/package.json`, Apache-2.0) is pinned exactly at 3.1192.0, the same
  release as `@aws-sdk/client-ssm` (they share the `@aws-sdk/*` and `@smithy/*` packages below). **Approved by the
  owner on 2026-12-23**: the other AWS call at synth, CloudFormation DescribeStacks of `[<prefix>-]VocCoreStack`, which
  tells a new deployment from an existing one when `workspacesNative` is not given (`lib/utils/deployed-record-read.ts`,
  `lib/utils/workspaces-native-detect.ts`; docs/deployment.md, the `workspacesNative` row). Loaded only when the CDK
  CLI runs the app with an account and that read is needed.

  The two clients' `@aws-sdk/*` and `@smithy/*` packages are their own in this lockfile (aws-cdk-lib bundles none),
  resolved with `npm install --before=<7 days ago>` so they are past the cooldown too (a bare install takes the
  newest transitive releases, often a day old; a package already in the lockfile keeps its version, so remove the
  newer ones from it first). The two are moved together, deliberately: run `lib/utils/deployed-record-read.test.ts`
  (what it maps: `ParameterNotFound` by `instanceof`, `CredentialsProviderError` and the failure causes by error name;
  the real clients through a canned request handler), `lib/utils/workspaces-native-detect.test.ts` and
  `lib/app-workspaces-native.test.ts`.
- The engineering images' own CPython (8.00.00) is pinned exactly in the four Dockerfiles: 3.15.3, from
  python-build-standalone release `20261215`
  (`cpython-3.15.3+20261215-aarch64-unknown-linux-gnu-install_only_stripped.tar.gz`, sha256
  `f3cc37a6c2bc9e6e7b1dbae6c4b831a9c40721e06030b8421d0dc1669057e46d`, as the release's
  [SHA256SUMS](https://github.com/astral-sh/python-build-standalone/releases/download/20261215/SHA256SUMS) lists it;
  MIT-licensed builds of PSF-licensed CPython), installed by `templates/orchestration/images/common/install-python.sh`,
  which checks the sha256 and the version it says. The stripped build (no debug symbols, 30 MB against 57 MB) is
  otherwise the `install_only` one; it needs glibc 2.17, which every base has. `lambda/engineering/runtime/test/
  test_engineering_images.py` (`HARNESS_PYTHON`) holds the four Dockerfiles to the one pin. To move it: take the
  release's SHA256SUMS line, update the Dockerfiles and the test, keep the KB binding's cp3xx hashes in step, rebuild
  the four images. The python image's base, `python:3.15.3-slim-bookworm`, is a separate pin: the repository's
  toolchain, held to the python gate pack's `[image] python`.
- `cdk-nag` (`voc-datalake/package.json`) is pinned exactly: `lib/utils/nag-ack.ts` renders finding ids the way
  cdk-nag 3.1.0's (unexported) `flattenCfnReference` does; `lib/nag-suppressions.test.ts` fails if a release
  renders them differently.

### Merging a Dependabot pull request

Every Dependabot pull request **fails `version: CHANGELOG ↔ package.json`** in the quality gates. That is
intended: every change on `main` bumps the version and records itself in `CHANGELOG.md`
([CONTRIBUTING.md → Versioning](../CONTRIBUTING.md#versioning-and-the-changelog)). To merge one:

1. Read the update and its upstream release notes.
2. Check out the branch, add a patch release section under `## [Unreleased]` in `CHANGELOG.md` (a
   `### Changed` or `### Security` bullet naming what moved and why it matters to a deployer).
3. In the repo root, `voc-datalake/` and `voc-datalake/frontend/`, run `npm version <x.y.z> --no-git-tag-version`.
4. Run `node scripts/check-version.mjs`, push, and merge once CI is green.

Several Dependabot pull requests merged together take one bump.

## License gate

`actions/dependency-review-action` compares the dependency graph of the pull request with its base. A
dependency the pull request **adds or changes** must carry a license from `allow-licenses` in
`.github/dependency-review-config.yml`; anything else fails (default deny). Development dependencies are
judged too. Unchanged dependencies are not judged, and a dependency with no detectable license is reported
but does not fail.

The list is permissive licenses plus MPL-2.0 (consumed unmodified only), CC-BY-4.0 (data), OFL-1.1 (fonts)
and the Python Software Foundation license; the config file explains each. The repository itself is MIT-0.

### When the gate refuses a dependency

1. Look for an alternative under an allowed license. That is the usual answer.
2. If the package is needed, decide whether its license works for an MIT-0 sample that others deploy and
   modify. Strong copyleft (GPL, AGPL) in shipped code does not.
3. If it does, add the package to `allow-dependencies-licenses` as a purl (`pkg:npm/<name>`,
   `pkg:pypi/<name>`) with a comment: the license, where the package runs (shipped or development only), and
   why that is acceptable. A maintainer reviews that line in the pull request.

## Vulnerability audit

`scripts/dependency-audit.mjs` runs the same way locally and in CI:

```bash
python3 -m venv /tmp/pip-audit && /tmp/pip-audit/bin/pip install pip-audit==2.10.1
PIP_AUDIT=/tmp/pip-audit/bin/pip-audit AUDIT_PYTHON=python3 node scripts/dependency-audit.mjs
# --skip-npm or --skip-pip to run one half
```

| Tree | How | Fails on |
|---|---|---|
| npm production dependencies | `npm audit --omit=dev` per lockfile | high or critical |
| npm development dependencies | `npm audit`, minus the production findings | critical (high is reported only) |
| Lambda layer requirements (all six) | pip resolves for the Lambda target (CPython 3.15, arm64: manylinux_2_28 or manylinux2014 wheels), then `pip-audit` | any known advisory |
| Code knowledge base pins (the engineering images) | resolved hashed and wheels only for the images' harness Python (CPython 3.15, arm64), then `pip-audit` | any known advisory |
| `requirements-dev.txt` | resolved for the host, then `pip-audit` | nothing (reported only) |

Development tools never ship to a Lambda or to the SPA bundle, so a high advisory in one should not block
unrelated pull requests; a critical one still runs on every contributor's machine and in CI, so it fails.
`pip-audit` reports no severity, so a layer advisory always fails. An audit that cannot run (network error,
broken lockfile, requirements that do not resolve) fails too: an empty result must mean "nothing known".

The audit only knows published advisories. Open ranges (`>=`) in the requirements files are audited at the
version pip resolves today, which is what a fresh layer build installs, not necessarily what is deployed.

### When the audit finds something

**Fix it** when a fixed release exists: update the direct dependency, or for a transitive npm one, the parent
that pulls it in (`npm update <pkg>` in that directory, or an `overrides` entry when the parent has not
released). For Python, raise the pin or floor in the requirements file. Then bump and record it as a
`### Security` bullet.

**Ignore it, reviewed and dated,** only when the vulnerable code cannot be reached (for example, a server
feature of a library we only use as a parser) or no fix exists yet. Add an entry to
`.github/dependency-audit-ignore.json`:

```json
{
  "id": "GHSA-xxxx-xxxx-xxxx",
  "package": "example-lib",
  "reason": "Only the CLI is affected; we import the parser module, never the CLI.",
  "expires": "2026-12-31"
}
```

`id` is the advisory id the audit printed (GHSA, PYSEC or CVE; a Python finding also matches on its aliases),
`reason` says why the risk does not apply or what is blocking the fix, and `expires` is at most 90 days ahead.
An expired or malformed entry fails the audit, so every ignore is looked at again. An entry that matched
nothing is printed as `UNUSED`: delete it.

## Freshness check

Dependabot proposes minor and patch updates only, and covers neither the Lambda runtimes, the Node / Python
lines nor the binaries pinned in the workflows. `npm run deps:freshness` (from the repo root, after `npm ci`
in each package so `npm outdated` can read the installed trees) lists everything that is behind its newest
release:

| Area | Compared | With |
|---|---|---|
| `npm` | every package of the six lockfiles (root, `voc-datalake`, `frontend`, `frontend/e2e`, `lambda/stream`, `tools/kiro-acp-bridge`) | the npm registry's `latest` (not the in-range `wanted`) |
| `pip` / `pip floor` | each `==` pin, and each `>=` / `~=` floor, in the six Lambda layers, the code knowledge base pins and `requirements-dev.txt` | PyPI. A floor is only informational: a fresh layer build already installs the newest release it allows |
| `Lambda runtime` | every `Runtime.PYTHON_3_x` / `Runtime.NODEJS_x_X` in `voc-datalake/lib` | the newest runtime the installed `aws-cdk-lib` knows |
| `toolchain` | `engines.node`, `.python-version`, the workflows' `node-version` / `python-version` | the newest Node LTS line and Python line (endoflife.date) |
| `GitHub Action`, `workflow tool` | each SHA-pinned `uses:` (its `# vX` comment) and `GITLEAKS_VERSION`, `ACTIONLINT_VERSION`, `ZIZMOR_VERSION` | the repository's latest GitHub release (`GITHUB_TOKEN` or `gh auth token` raises the API limit) |

Each line is classed `major`, `minor` or `patch`, majors first. Majors are upgraded deliberately, one at a
time on their own release branch (the reason Dependabot ignores them). A newer Python line than the Lambda
runtime does not mean Lambda supports it yet: the `Lambda runtime` line is the one that says so.

A Lambda runtime and CI's move together, in the same change. Every workflow's `setup-python` reads
`.python-version`, which `voc-datalake/lambda/shared/test/test_python_runtime_lockstep.py` holds equal to the stacks'
`Runtime.PYTHON_3_x` (3.15). Node is pinned: every workflow's `setup-node` names `.nvmrc`'s exact version
(26.13.1), whose major the stacks' `Runtime.NODEJS_x_X` run, the agent images install it, and every package's
`engines.node` is `>=26.13.0 <27`, the pin's major (`test_node_runtime_lockstep.py` holds them all equal). The one
exception is the voice relay (`lib/stacks/voice-relay.ts`): it is not a Lambda but an AgentCore Runtime on `NODE_22`,
the newest Node AgentCore's direct code deployment takes, and the test holds it there so the exclusion is looked at
again when AgentCore takes a newer one. While the pin is behind the newest Node LTS line or Lambda's newest Node
runtime, `deps:freshness` lists it as a `major` (`toolchain` and `Lambda runtime`) on every run: a standing finding, on
purpose, until the owner moves the pin. ruff's and pyright's Python 3.12 is the local floor, not what CI runs.

`--json` prints the findings as JSON; `--fail-on major|minor|patch` exits 1 when a finding at or above that
level exists. Exit 2 means a check could not run (no network, a directory without `node_modules`); it is
listed under **Not checked**, so a short report never hides an unchecked area.

## Scheduled failure watch

A scheduled run has no pull request and no author, so nobody is notified when it turns red. After every
scheduled run of a watched workflow (today, `dependency audit`), the watch:

- opens an issue titled `Scheduled workflow failing: <workflow>` when the run failed or timed out, or
  comments on the open one;
- comments and closes the issue when a later scheduled run is green.

Pull-request, push and manual runs never touch the issue. To triage, open the run linked in the latest
comment. For the audit, follow the section above. A manual run (workflow_dispatch) shows whether a fix on
`main` worked, but only the next green scheduled run closes the issue. To watch a new scheduled
workflow, add its `name:` under `workflow_run.workflows` in `scheduled-failure-watch.yml`.
