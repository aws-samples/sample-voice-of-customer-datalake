#!/usr/bin/env bash
# Every gate; a green run here is a green CI run. Run it ONCE, on the release branch, just before it is
# pushed for its PR. Topic/agent branches use scripts/validate-affected.sh instead (CONTRIBUTING.md).
#
# Each step is a hard stop with zero findings allowed. Gates whose pre-existing findings are not
# fixed yet are NOT here: scripts/quality-baseline.sh counts them, and a gate moves from there to
# here in the change that brings it to zero. That list only ever shrinks.
#
# The steps run in independent LANES at once (each lane runs its own steps in order), and every step
# writes its own log. The first failing step stops the run (the other lanes are stopped too) and its
# log tail is printed; a table of every step's status and duration ends each run.
#
#   bash scripts/validate.sh                  every step but the opt-in e2e one, lanes in parallel, fail fast
#   bash scripts/validate.sh --serial         every step one after another (the old behaviour)
#   bash scripts/validate.sh --keep-going     do not stop the other lanes when a step fails
#   bash scripts/validate.sh --only python,cdk   only the steps tagged with one of these groups
#   bash scripts/validate.sh --lane py,tsc    only the steps of these lanes (CI runs one lane per job)
#   bash scripts/validate.sh --lane py1,py2,pycov   the pytest step as CI runs it: two shards, then their coverage combined
#   bash scripts/validate.sh --lane audit     the synth-based audit steps alone, with the vite build they need (a CI job)
#   bash scripts/validate.sh --list           print the steps a run takes (lane, groups, name) and exit
#   bash scripts/validate.sh --pytest-first   run the pytest step alone, then every other lane (for a loaded machine)
#   bash scripts/validate.sh --dry-run        schedule and report every step with its command replaced by a no-op
#   bash scripts/validate.sh --failed         only the steps that did not pass in the last run (FAIL, stopped, not-run), each
#                                             in incremental mode (below)
#   bash scripts/validate.sh --incremental    every step, in incremental mode (a local shortcut: never the gate)
#
# Incremental mode (8.00.00, local only; docs/coverage-gate.md → Incremental local runs): the pytest steps and the three
# vitest suites first re-run the tests that failed in the last run (a failure stops the step there), then only the
# tests a change since the step's last green run reaches, untraced: their coverage gates are not judged and the full
# run's coverage data is left as it is. CodeQL, the audit synth and the detector tests are skipped while their inputs
# are as on their last green run. A run without these flags, and CI, runs every step as defined below; locally it also
# records the tree each of those steps passed on (.cache/validate/incremental, VALIDATE_STATE_DIR) and the suites'
# junit / JSON reports in its log folder.
#
# Groups (used by scripts/validate-affected.sh): python, frontend, cdk, stream = every step of that
# package; <package>-static = its lint/type/dead-code steps; <package>-tests = its test suite
# (cdk-tests includes the vite build it needs); bridge; repo (version, gitleaks, jscpd); codeql; tenets, commit (the
# local AI reviews, scripts/ai-review/: against TENETS.md, and of the whole change; need kiro-cli or claude, else skipped);
# audit = every code-audit detector step, or one family: audit-py-synth, audit-callers, audit-patterns,
# audit-clones-py, audit-clones-ts, audit-ts, audit-unions, audit-locale, audit-tools (docs/code-audit.md); e2e-mock (the
# dev-mock e2e run, scripts/mock-e2e.sh, 7.185.00); evals (the assistant evals on their recorded models, opt-in).
# Env: VALIDATE_PYTEST_WORKERS (pytest-xdist workers; default: CPUs - 4, at least 2, at most 32),
#      VALIDATE_ESLINT_CONCURRENCY (eslint's worker threads; default half the CPUs, 1-8), VALIDATE_CPUS (the CPU count; default
#      `nproc`, the CPUs this run may use: taskset's affinity counts, `getconf` would count every core),
#      VALIDATE_LOG_DIR (default $VALIDATE_LOG_ROOT/<timestamp>), PYTHON_BIN (default: voc-datalake/.venv, else the main checkout's, else python3),
#      VALIDATE_SKIP_CODEQL=1 (skip the CodeQL step), CODEQL_THREADS (default: half the CPUs, at most 16), VOC_CODEQL_MAX_LOAD / VOC_CODEQL_MAX_WAIT (CodeQL waits while the 5-minute load is at or over it, default 0.85 x the machine's online CPUs, never VALIDATE_CPUS, at most that many minutes, default 60),
#      AI_REVIEW=auto|kiro|claude|off (the AI reviews; scripts/ai-review/review.mjs),
#      VALIDATE_LOG_ROOT (where runs are logged and --failed looks for the newest one; default .cache/validate/logs),
#      VALIDATE_SAMPLE=1 (off by default: a read-only sampler of memory, swap, vitest workers and load into the run's
#      samples.tsv, every VALIDATE_SAMPLE_SECONDS, default 5; scripts/validate-sampler.mjs).
# A big machine (one setting per machine, e.g. in its shell profile; unset on a laptop and in CI = the lanes above):
#      VOC_VALIDATE_JOBS=N (N > 1): the POOL. Every step is a job of its own, up to N at once, the longest chain first
#        (by the last run's timings); the few orders the lanes kept are kept (`needs` below). Same steps, same
#        commands, same report and exit code; the first failure stops the run (--keep-going: every step whose
#        prerequisites passed still runs). CodeQL's two languages run side by side, the CDK suite on
#        VALIDATE_CDK_VITEST_WORKERS (CPUs/6, 4-32) workers, the detector tests on VALIDATE_AUDIT_TEST_WORKERS
#        (CPUs/12, 2-16) xdist workers; pytest on CPUs/2 workers (at most 32) and CodeQL on CPUs/4 threads (at most
#        16) a language, unless set.
#      On a machine with more than one NUMA node (/sys/devices/system/node/node1), a run not already pinned re-runs
#        itself under `taskset -c <node 0's cpulist>`, so it shares node 0's CPUs and leaves the other nodes' to other work
#        (VALIDATE_PINNED=1 marks it; skipped in CI, or without taskset). A laptop and CI have one node: no change.
#        A command run by hand takes the same pin and caps: `bash scripts/pinned.sh <command…>` (scripts/lib/pin.sh).
#      VOC_VALIDATE_RAM=<dir>|off: the rebuildable caches (.cache/{codeql,coverage,audit,validate/tsc}) and every
#        step's TMPDIR in RAM, the old paths kept as links (scripts/validate-ram.sh). Default with the pool:
#        /dev/shm/voc-validate-<uid> when /dev/shm exists, else off; used only when it is this user's own (mode
#        700). After a reboot the links' folders come back empty: a cold run, nothing breaks; with RAM off a
#        dangling link is replaced by an empty folder, a live one is kept and named.
#
# bash 3.2 (macOS /bin/bash) compatible on purpose: no associative arrays, no `wait -n`.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
ROOT="$PWD"
# On a machine of several NUMA nodes, run on node 0 alone (see the header), before any option is read, so every run
# (--only, --failed, --lane) is pinned and every step inherits it. When and when not: scripts/lib/pin.sh, which
# scripts/pinned.sh (a hand-run command, pinned the same way) shares.
# shellcheck source=lib/pin.sh
. "$ROOT/scripts/lib/pin.sh"
if NODE0_CPUS="$(pin_node0_cpus)"; then
  export VALIDATE_PINNED=1
  exec taskset -c "$NODE0_CPUS" "$BASH" "$ROOT/scripts/validate.sh" "$@"
fi
CDK="$ROOT/voc-datalake"
FRONTEND="$CDK/frontend"
STREAM="$CDK/lambda/stream"
KNIP_PROD="$ROOT/scripts/knip-production.mjs"
# Incremental TypeScript state, per worktree. NOT under node_modules: node_modules is shared between
# worktrees through a symlink, and a shared .tsbuildinfo could make one worktree's check trust another's.
TSC_CACHE="$ROOT/.cache/validate/tsc"

# The tree's voc-datalake/.venv, else the main checkout's (a worktree without one), else python3 (scripts/lib/pin.sh).
if [[ -z "${PYTHON_BIN:-}" ]]; then PYTHON_BIN="$(pin_python_bin "$ROOT" validate)"; fi
PATH="$(dirname "$PYTHON_BIN"):$PATH"   # ruff, vulture, pytest from the same environment
# The CPUs this run may use: nproc honours taskset's affinity (getconf counts every core of the machine).
CPUS="${VALIDATE_CPUS:-$(env -u OMP_NUM_THREADS -u OMP_THREAD_LIMIT nproc 2>/dev/null \
  || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)}"
PYTEST_WORKERS_GIVEN="${VALIDATE_PYTEST_WORKERS:+1}"   # the pool sizes them itself unless given
if [[ -z "${VALIDATE_PYTEST_WORKERS:-}" ]]; then
  VALIDATE_PYTEST_WORKERS=$(( CPUS > 6 ? CPUS - 4 : 2 ))
  (( VALIDATE_PYTEST_WORKERS > 32 )) && VALIDATE_PYTEST_WORKERS=32   # more workers than this only contend
fi
# eslint's typed lint on worker threads: half the CPUs (what `auto` took on a small machine), at most 8 (`auto` took
# half of every core on a big one), at least 1.
VALIDATE_ESLINT_CONCURRENCY="${VALIDATE_ESLINT_CONCURRENCY:-$(( CPUS / 2 > 8 ? 8 : (CPUS / 2 > 1 ? CPUS / 2 : 1) ))}"
# The CDK suite keeps vitest's 5 s default for local runs (a hung test reports fast). Here it runs
# beside three other lanes, and its in-process VocApiStack synths take 1–3 s on an idle machine, so
# load alone could cross 5 s. A per-test timeout is not an assertion: nothing a test checks changes.
# The same value covers hooks: a file's beforeAll synth (default 10 s) timed out under CI load once (5.48.05).
VALIDATE_VITEST_TIMEOUT_MS="${VALIDATE_VITEST_TIMEOUT_MS:-30000}"
# Locally a baseline row whose file now reaches the coverage floor is deleted (and named) instead of failing the
# step, so the one-line fix lands in the commit; CI cannot edit files and stays strict (docs/coverage-gate.md).
if [[ -n "${GITHUB_ACTIONS:-}" ]]; then COVERAGE_PRUNE=""; else COVERAGE_PRUNE="--prune-graduated"; fi
export ROOT CDK FRONTEND STREAM KNIP_PROD TSC_CACHE PYTHON_BIN PATH VALIDATE_PYTEST_WORKERS VALIDATE_VITEST_TIMEOUT_MS CPUS COVERAGE_PRUNE
export VALIDATE_ESLINT_CONCURRENCY

# ---- Options ----
SERIAL=0; FAIL_FAST=1; ONLY=""; LANE_ONLY=""; LIST=0; PYTEST_FIRST=0; DRY_RUN=0; FAILED_ONLY=0; INCREMENTAL=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --serial) SERIAL=1 ;;
    --keep-going) FAIL_FAST=0 ;;
    --only) ONLY="${2:?--only needs a comma-separated group list}"; shift ;;
    --only=*) ONLY="${1#--only=}" ;;
    --lane) LANE_ONLY="${2:?--lane needs a comma-separated lane list}"; shift ;;
    --lane=*) LANE_ONLY="${1#--lane=}" ;;
    --list) LIST=1 ;;
    --pytest-first) PYTEST_FIRST=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --failed) FAILED_ONLY=1 ;;
    --incremental) INCREMENTAL=1 ;;
    -h|--help) awk 'NR > 1 && !/^#/ { exit } NR > 1 { print }' "$0"; exit 0 ;;   # the whole header comment
    *) printf 'validate: unknown option %s (see --help)\n' "$1" >&2; exit 2 ;;
  esac
  shift
done
POOL_JOBS="${VOC_VALIDATE_JOBS:-0}"
[[ "$POOL_JOBS" =~ ^[0-9]+$ ]] || { printf 'validate: VOC_VALIDATE_JOBS must be a number (got %s)\n' "$POOL_JOBS" >&2; exit 2; }
[[ "$SERIAL" -eq 1 ]] && POOL_JOBS=0   # --serial means one step after another
# The pool's machine has the cores for wider suites (measured on 192 cores, each the same tests and results): CodeQL's
# languages side by side (scripts/codeql.sh); the CDK suite on CPUs / 6 workers, 4 to 32, instead of its config's 4
# (sized for a 12-core laptop; 32 workers: 185 s -> 91 s); the detector tests, independent read-only scans of the
# tree, on CPUs / 12 pytest-xdist workers, 2 to 16, one file per worker (16: 190 s -> 46 s). Unset = the suites' own
# defaults (the lanes; CI's audit job sets VALIDATE_AUDIT_TEST_WORKERS=4, quality-gates.yml, its runner's vCPUs, as the
# job runs alone on it); each can be set by hand like VALIDATE_PYTEST_WORKERS.
clamp() { local v=$(( $1 )); (( v < $2 )) && v=$2; (( v > $3 )) && v=$3; printf '%s' "$v"; }
VALIDATE_CDK_VITEST_WORKERS="${VALIDATE_CDK_VITEST_WORKERS:-}"; VALIDATE_AUDIT_TEST_WORKERS="${VALIDATE_AUDIT_TEST_WORKERS:-}"
# The big consumers share the cores instead of each taking all of them (the lanes ran them partly one after another):
# pytest on CPUs / 2 workers, each CodeQL language on CPUs / 4 threads (the step's default is CPUs / 2), unless set.
# The stream suite beside every other job takes the CDK suite's load timeouts (a beforeAll import crossed vitest's 10 s
# default twice in the pool's runs; a timeout is not an assertion).
VALIDATE_POOL=""
if [[ "$POOL_JOBS" -gt 1 ]]; then
  VALIDATE_POOL=1
  export CODEQL_PARALLEL="${CODEQL_PARALLEL:-1}"
  export CODEQL_THREADS="${CODEQL_THREADS:-$(clamp "CPUS / 4" 1 16)}"
  # (--pytest-first runs it alone, before the pool: it keeps every core then)
  [[ -n "$PYTEST_WORKERS_GIVEN" || "$PYTEST_FIRST" -eq 1 ]] || VALIDATE_PYTEST_WORKERS="$(clamp "CPUS / 2" 2 32)"
  VALIDATE_CDK_VITEST_WORKERS="${VALIDATE_CDK_VITEST_WORKERS:-$(clamp "CPUS / 6" 4 32)}"
  VALIDATE_AUDIT_TEST_WORKERS="${VALIDATE_AUDIT_TEST_WORKERS:-$(clamp "CPUS / 12" 2 16)}"
fi
export VALIDATE_CDK_VITEST_WORKERS VALIDATE_AUDIT_TEST_WORKERS VALIDATE_POOL

# ---- Steps: lane | groups | name | command (run with `bash -euo pipefail -c`) ----
# Lanes: py (pytest-xdist alone: the longest step of the gate, 2,894 s of CI's 3,157 s py lane in run 51573217767),
# tsc (type checks, knip, small node checks, most code-audit detectors), lint (the Python lint, types and test checks
# first, ruff to orchestration: validate, 262 s that ran before pytest in the py lane until 8.00.00; then eslint — typed, on
# `--concurrency $VALIDATE_ESLINT_CONCURRENCY` (half the CPUs, at most 8) worker threads — jscpd, gitleaks, ts_reachability), test (vite build,
# then the CDK and stream vitest suites: the CDK stacks stage frontend/dist as an asset), audit (8.00.00: the
# synth-based audit detectors and their tests, which stage frontend/dist too: named alone, as CI does, the lane runs
# the vite build first itself; any other run folds it into the test lane after the build, as before, so one machine
# never builds frontend/dist twice at once), web (the frontend vitest suite, which needs no build); sec (CodeQL); e2e (the
# dev-mock e2e run, 7.185.00: one browser-bound step); py1, py2, pycov (CI's split of the py lane, 8.00.00: the two
# pytest shards and the combine of their coverage; opt-in by lane, so a run that does not name them keeps the py lane).
# CI runs each lane as its own job (.github/workflows/quality-gates.yml, `--lane <name>`; py1, py2 and pycov in place
# of py), so a lane's steps never share a runner with another lane's.
S_LANE=(); S_GROUPS=(); S_NAME=(); S_CMD=(); S_NEEDS=(); S_ALSO=()
def() { S_LANE+=("$1"); S_GROUPS+=("$2"); S_NAME+=("$3"); S_CMD+=("$4"); S_NEEDS+=(""); S_ALSO+=(""); }
# `needs <step> <earlier step>...`: in the pool (VOC_VALIDATE_JOBS) <step> starts only after each named step that this
# run selected has passed. The lanes keep these orders by running their steps one after another.
step_index() { local i; for i in "${!S_NAME[@]}"; do [[ "${S_NAME[$i]}" == "$1" ]] && { printf '%s' "$i"; return 0; }; done
  printf 'validate: no step named %s\n' "$1" >&2; return 1; }
needs() { local s d; s="$(step_index "$1")" || exit 2; shift
  for d in "$@"; do d="$(step_index "$d")" || exit 2; S_NEEDS[$s]="${S_NEEDS[$s]} $d"; done; }

# Python (voc-datalake/: ruff.toml, pyproject.toml, pytest.ini, pyrightconfig.json). The static steps run in the lint lane, so
# pytest starts at once in a py lane of its own (on CI its own job), and a ruff finding still fails within seconds.
def lint python,python-static               "ruff"                               'cd "$CDK" && ruff check lambda plugins scripts templates/orchestration/images'
def lint python,python-static               "vulture: production code"           'cd "$CDK" && bash scripts/lint-python.sh --dead-code'
def lint python,python-static               "vulture: test-support code"         'cd "$CDK" && bash scripts/lint-python.sh --dead-code-tests'
# pyright standard mode + reportUnnecessary* (pyrightconfig.json); zero errors.
def lint python,python-static               "pyright"                            'cd "$CDK" && npx --prefix "$ROOT" pyright --pythonpath "$PYTHON_BIN"'
# Production code only (pyrightconfig.production.json): no use of another module's private names.
def lint python,python-static               "pyright: production (private usage)" 'cd "$CDK" && npx --prefix "$ROOT" pyright --pythonpath "$PYTHON_BIN" -p pyrightconfig.production.json'
# Every pytest test asserts something (directly or through a helper it calls).
def lint python,python-static               "check_tests_assert"                 'cd "$CDK" && out="$("$PYTHON_BIN" scripts/check_tests_assert.py)" && [ -z "$out" ] || { printf "%s\n" "$out"; exit 1; }'
# Every test that bounds its own running time is marked `timing` (scripts/check_timing_tests.py).
def lint python,python-static               "check_timing_tests"                 'cd "$CDK" && "$PYTHON_BIN" scripts/check_timing_tests.py'
# The API's tests import its modules bare, and no test file imports one both ways (scripts/check_test_imports.py).
def lint python,python-static               "check_test_imports"                 'cd "$CDK" && "$PYTHON_BIN" scripts/check_test_imports.py'
# The orchestration templates (voc-datalake/templates/orchestration): schemas, skills, cards, flows, automations, gates,
# eval cases, no placeholder, and the compiled bundle equal to a fresh compile (lambda/engineering/orchestration).
def lint python,python-static               "orchestration: validate"            'cd "$CDK/lambda" && "$PYTHON_BIN" -m engineering.orchestration validate'
# The Python suite (scripts/pytest-suite.sh): pytest-xdist, `loadgroup` keeping @pytest.mark.xdist_group tests on one worker.
# Coverage is gated per file (docs/coverage-gate.md): the check runs after the suite.
# Tests marked `timing` (they bound their own running time) are left out of that parallel, traced run and
# run after it in ONE process, untraced, so neither the tracer nor the other workers decide their result.
# Both runs load the network guard (lambda/shared/test/network_guard.py, 7.626.00): a test whose run sends a real HTTP
# request through botocore, one no mock answered, fails (a child pytest that inherits the environment too).
def py   python,python-tests                "pytest"                             'cd "$ROOT" && bash scripts/pytest-suite.sh all'
# CI's split of that one step (8.00.00): the same suite in two shards at once, one job each (lanes py1, py2: shard 1 =
# the test modules under lambda/api/ and lambda/jobs/ but retention/ and workspace_delete/, shard 2 = every other,
# lambda/shared/test/pytest_shard.py; shard
# 2 also runs the timing tests), each keeping its coverage data, then a third job (lane pycov) that combines the two and
# runs the same reports and per-file gate on the combined data. OPT-IN by lane: only a run that names these lanes
# (`--lane py1,py2,pycov`; `--failed` after one) takes them, so the full gate keeps the one step above. Named together
# without the pool, the three run one after another in one lane (the combine reads what the shards wrote).
def py1  python,python-tests                "pytest: shard 1/2"                  'cd "$ROOT" && bash scripts/pytest-suite.sh shard 1'
def py2  python,python-tests                "pytest: shard 2/2"                  'cd "$ROOT" && bash scripts/pytest-suite.sh shard 2'
def pycov python,python-tests               "pytest: coverage (shards combined)" 'cd "$ROOT" && bash scripts/pytest-suite.sh combine'

# Release bookkeeping: CHANGELOG.md's newest release = the version in every platform package.json.
def tsc  repo                               "version: CHANGELOG ↔ package.json"  'cd "$ROOT" && node --test scripts/check-version.test.mjs scripts/validate-affected.test.mjs && node scripts/check-version.mjs'
# The repo scripts' own tests: the coverage gate, the PR description check, the dependency audit and
# scheduled-failure watch, the AI reviews and the review gate's record (scripts/ai-review/), and the git hooks
# (the pre-push hook's verdict parsing, the pre-commit hook's review gate check).
def tsc  repo                               "node: coverage gate tests"          'cd "$ROOT" && node --test scripts/coverage/check-per-file-coverage.test.mjs'
def tsc  repo                               "node: PR description check"         'cd "$ROOT" && node --test scripts/pr-checks/*.test.mjs'
def tsc  repo                               "node: AI review tests"              'cd "$ROOT" && node --test scripts/ai-review/*.test.mjs'
# Two reviews of the change since the branch's upstream (else origin/main; AI_REVIEW_BASE picks another; after a push
# the upstream is the branch itself, so only unpushed work is reviewed) by the developer's OWN coding agent (kiro-cli, else claude;
# scripts/ai-review/review.mjs): against TENETS.md, and a whole-change review like the GitHub PR review, so its
# findings are fixed before the push. No credential lives in the repository: neither CLI installed, not signed in,
# or CI = skipped with a notice. A complete VIOLATION / MUST-FIX fails; AI_REVIEW=off skips both. Their own groups
# (`tenets`, `commit`), so validate-affected.sh never spends a model call; they run in the full gate, once per release.
def tsc  tenets                             "tenets: AI review"                  'cd "$ROOT" && node scripts/ai-review/review.mjs --kind tenets'
def lint commit                             "commit: AI review"                  'cd "$ROOT" && node scripts/ai-review/review.mjs --kind commit'
def tsc  repo                               "node: dependency scripts tests"     'cd "$ROOT" && node --test scripts/dependency-audit.test.mjs scripts/dependency-freshness.test.mjs scripts/dependency-overrides.test.mjs scripts/scheduled-failure-watch.test.mjs'
def tsc  repo                               "node: git hook tests"               'cd "$ROOT" && node --test scripts/git-hooks/*.test.mjs'
def tsc  repo                               "node: validate.sh scheduling"      'cd "$ROOT" && node --test scripts/validate.test.mjs scripts/pytest-suite.test.mjs scripts/incremental.test.mjs scripts/validate-ram.test.mjs scripts/codeql.test.mjs scripts/pinned.test.mjs scripts/load-wait.test.mjs scripts/mock-e2e.test.mjs scripts/validate-sampler.test.mjs scripts/dev-npm.test.mjs'
# Secrets in the working tree (.gitleaks.toml: default rules + the platform's token formats, build
# output and dependencies allowlisted by path; .gitleaksignore for reviewed fingerprints).
def lint repo                               "gitleaks: working tree"             'cd "$ROOT" && bash scripts/gitleaks-tree.sh'
# CodeQL security-and-quality over JS/TS and Python, zero errors AND warnings (scripts/codeql.sh,
# accepted findings in scripts/codeql-summary.mjs). Its own lane: ~5 min on half the cores. Skipped on
# GitHub Actions, where the repository's CodeQL code scanning runs the same analysis on every PR;
# locally a missing CLI fails (brew install codeql). VALIDATE_SKIP_CODEQL=1 skips it on purpose.
# On a shared machine it runs under `suite-lock.sh codeql` (one CodeQL run at a time, the waiters in turn), and first
# waits while the machine's 5-minute load average is at or over VOC_CODEQL_MAX_LOAD (default 0.85 x the machine's online
# CPUs, never the node it is pinned to), checking every 30 s, at most VOC_CODEQL_MAX_WAIT minutes (60), then starts
# with a warning (scripts/lib/load-wait.sh: /proc/loadavg, or sysctl vm.loadavg on macOS; no wait in CI).
def sec  codeql                             "codeql: security and quality"       'cd "$ROOT" && if [ -n "${GITHUB_ACTIONS:-}" ] || [ "${VALIDATE_SKIP_CODEQL:-0}" = 1 ]; then echo "codeql: skipped (GitHub code scanning / VALIDATE_SKIP_CODEQL)"; else CODEQL_STRICT=1 CODEQL_THREADS="${CODEQL_THREADS:-$(( CPUS / 2 > 16 ? 16 : (CPUS / 2 > 1 ? CPUS / 2 : 1) ))}" bash scripts/suite-lock.sh codeql -- bash scripts/lib/load-wait.sh codeql "${VOC_CODEQL_MAX_LOAD:-}" "${VOC_CODEQL_MAX_WAIT:-60}" -- bash scripts/codeql.sh; fi'
# TypeScript. `tsc -b` gets --force: its up-to-date check trusts the shared node_modules/.tmp buildinfo.
def tsc  frontend,frontend-static           "tsc: frontend app + node configs"   'cd "$FRONTEND" && npx tsc -b --noEmit --force'
def tsc  frontend,frontend-static           "tsc: frontend specs"                'cd "$FRONTEND" && npx tsc -p tsconfig.test.json --noEmit --incremental --tsBuildInfoFile "$TSC_CACHE/frontend-specs.tsbuildinfo"'
# The e2e suite's own package (frontend/e2e: specs, lib/, unit/): frontend/eslint.config.js leaves it out on the word
# that this command checks it, and Playwright strips types without checking them (7.239.00: run nowhere before).
def tsc  frontend,frontend-static           "tsc: e2e suite"                     'cd "$FRONTEND/e2e" && npx tsc --noEmit -p tsconfig.json'
def tsc  stream,stream-static               "tsc: stream Lambda"                 'cd "$STREAM" && npx tsc --noEmit --incremental --tsBuildInfoFile "$TSC_CACHE/stream.tsbuildinfo"'
def tsc  cdk,cdk-static                     "tsc: CDK app"                       'cd "$CDK" && npx tsc -p tsconfig.json --noEmit --incremental --tsBuildInfoFile "$TSC_CACHE/cdk.tsbuildinfo"'
def tsc  cdk,cdk-static                     "tsc: CDK scripts + configs"         'cd "$CDK" && npx tsc -p tsconfig.tools.json'
def lint cdk,cdk-static                     "eslint: CDK app"                    'cd "$CDK" && npx eslint . --max-warnings 0 --concurrency "$VALIDATE_ESLINT_CONCURRENCY"'
def lint frontend,frontend-static           "eslint: frontend"                   'cd "$FRONTEND" && NODE_OPTIONS="${NODE_OPTIONS:+$NODE_OPTIONS }--max-old-space-size=6144" npx eslint . --max-warnings 0 --concurrency "$VALIDATE_ESLINT_CONCURRENCY"'
def lint stream,stream-static               "eslint: stream Lambda"              'cd "$STREAM" && npx eslint . --max-warnings 0 --concurrency "$VALIDATE_ESLINT_CONCURRENCY"'
# The gate code itself (eslint-rules/eslint.config.mjs): no package config can reach outside its directory.
def lint repo,cdk,cdk-static                 "eslint: gate rules (eslint-rules/)"  'cd "$ROOT/eslint-rules" && "$CDK/node_modules/.bin/eslint" . --max-warnings 0'
def tsc  cdk,cdk-static                     "knip: CDK app"                      'cd "$CDK" && npx knip --no-progress'
def tsc  cdk,cdk-static                     "knip --production: CDK app"         'cd "$CDK" && npx knip --no-progress --config "$KNIP_PROD" --production --strict'
def tsc  frontend,frontend-static           "knip: frontend"                     'cd "$FRONTEND" && npx knip --no-progress'
def tsc  frontend,frontend-static           "knip --production: frontend"        'cd "$FRONTEND" && npx knip --no-progress --config "$KNIP_PROD" --production --strict'
def tsc  stream,stream-static               "knip: stream Lambda"                'cd "$STREAM" && npx knip --no-progress'
def tsc  stream,stream-static               "knip --production: stream Lambda"   'cd "$STREAM" && npx knip --no-progress --config "$KNIP_PROD" --production --strict'
def tsc  frontend,frontend-static           "node: frontend i18n script tests"   'cd "$FRONTEND" && node scripts/i18n-check.test.mjs && node --test scripts/set-nested.test.mjs scripts/fix-i18n-helpers.test.mjs'
def tsc  frontend,frontend-static           "node: SRP sign-in script tests"     'cd "$FRONTEND" && node --test scripts/cognito-id-token.test.mjs'
# Every key the source uses exists in English, and no locale misses/adds keys (untranslated values only warn).
def tsc  frontend,frontend-static           "node: frontend i18n audit"          'cd "$FRONTEND" && { out="$(node scripts/i18n-check.mjs)" || { printf "%s\n" "$out"; exit 1; }; }'
# Every fetchApi call site in the SPA has a dev-mock route that answers it (frontend/mock-coverage.json).
def tsc  frontend,frontend-static           "node: frontend mock coverage"       'cd "$FRONTEND" && node --test scripts/check-mock-coverage.test.mjs scripts/mock-corpus.test.mjs scripts/mock-faceted-scope.test.mjs scripts/mock-scope.test.mjs scripts/mock-edit-stamp.test.mjs scripts/mock-reprocess.test.mjs scripts/mock-erasure.test.mjs scripts/mock-methodology.test.mjs scripts/mock-users.test.mjs scripts/mock-workspaces.test.mjs scripts/mock-document-revise.test.mjs scripts/mock-prototype-feedback.test.mjs scripts/mock-forms-events.test.mjs scripts/mock-product-sources.test.mjs scripts/mock-source-runs.test.mjs scripts/mock-plans.test.mjs scripts/mock-app-names.test.mjs scripts/mock-connect-pin.test.mjs scripts/mock-assistant-plans.test.mjs scripts/mock-participants-workspace.test.mjs scripts/mock-radar-brands.test.mjs scripts/mock-category-access.test.mjs && node scripts/check-mock-coverage.mjs'
# Duplication across code and tests, whole repo (.jscpd.json: threshold 0). The SPA imports the modules it
# shares with the stream Lambda through @stream (frontend/streamSource.ts), so there is no mirror to exclude.
# .jscpd.json skips import lines and, its last three ignorePattern entries, a spec's vi.mock(...) statements: like imports
# they declare its module doubles and must stay in the spec (vi.mock is hoisted), so neighbouring specs repeat them.
def lint repo                               "jscpd"                              'cd "$ROOT" && npx jscpd --fail-on-empty --reporters console --silent'
# GitHub Actions workflows: pinned actionlint (+ shellcheck) and zizmor --offline, every finding fails.
def lint repo                               "actions: actionlint + zizmor"       'cd "$ROOT" && node --test scripts/actions-lint.test.mjs && bash scripts/actions-lint.sh'
def tsc  bridge                             "node: kiro-acp-bridge tests"        'cd "$ROOT/tools/kiro-acp-bridge" && node --test test/*.test.mjs'

# Tests that need the built SPA: the CDK stacks stage frontend/dist as an asset. Built once per run. Its groups
# include those of every step that synthesizes the app (audit-py-synth, audit-tools), so `--only <group>` builds it too.
def test frontend,frontend-static,cdk,cdk-tests,audit,audit-py-synth,audit-tools "vite build: frontend" 'cd "$FRONTEND" && npx vite build --logLevel warn'
# Code audit (the detectors are described below): the CDK-contract and bundle-aware detectors share one offline synth,
# cached in .cache/audit/ (py_assembly.py). They run in ONE step, one after another (every one runs; the
# worst exit wins), so the cache is built once and no two synths ever write it at the same time. The synth
# stages frontend/dist (VocApiStack's website asset), so the step follows the vite build, which carries its
# group for that reason, and comes before the vitest suites so a failing suite cannot leave it unrun.
def audit audit,audit-py-synth              "audit: py_reachability + py_env_contract + py_iam_contract + py_layers + py_sfn_errors + py_shared_constants + py_doc_refs + clones_struct.py --kind function" 'cd "$ROOT" && if [ -n "${VALIDATE_DISK_TMPDIR:-}" ]; then export TMPDIR="$VALIDATE_DISK_TMPDIR"; fi && rc=0 && for d in scripts/audit/py_reachability.py scripts/audit/py_env_contract.py scripts/audit/py_iam_contract.py scripts/audit/py_layers.py scripts/audit/py_sfn_errors.py scripts/audit/py_shared_constants.py scripts/audit/py_doc_refs.py "scripts/audit/clones_struct.py --kind function"; do "$PYTHON_BIN" $d || { r=$?; echo "audit: $d exited $r"; [ "$r" -gt "$rc" ] && rc=$r; }; done; exit "$rc"'
# The detector tests synth the app too (test_py_reachability, test_py_sfn_errors, test_py_shared_constants
# read the real tree), so they run in this lane after the vite build, never where frontend/dist is missing.
def audit audit,audit-tools                 "audit: detector tests"              'cd "$ROOT" && if [ -n "${VALIDATE_DISK_TMPDIR:-}" ]; then export TMPDIR="$VALIDATE_DISK_TMPDIR"; fi && "$PYTHON_BIN" -m pytest -c scripts/audit/pytest.ini scripts/audit scripts/test_suite_lock.py ${VALIDATE_AUDIT_TEST_WORKERS:+-n "$VALIDATE_AUDIT_TEST_WORKERS" --dist loadfile} && node --test scripts/audit/*.test.mjs'
def test cdk,cdk-tests                      "vitest: CDK app"                    'cd "$CDK" && npx vitest run --testTimeout "$VALIDATE_VITEST_TIMEOUT_MS" --hookTimeout "$VALIDATE_VITEST_TIMEOUT_MS" ${VALIDATE_CDK_VITEST_WORKERS:+--maxWorkers "$VALIDATE_CDK_VITEST_WORKERS"}'
def test stream,stream-tests                "vitest: stream Lambda"              'cd "$STREAM" && rm -rf "$ROOT/.cache/coverage/stream" && npx vitest run ${VALIDATE_POOL:+--testTimeout "$VALIDATE_VITEST_TIMEOUT_MS" --hookTimeout "$VALIDATE_VITEST_TIMEOUT_MS"} --coverage.enabled --coverage.reporter=json-summary --coverage.reportsDirectory="$ROOT/.cache/coverage/stream" && cd "$ROOT" && node scripts/coverage/check-per-file-coverage.mjs $COVERAGE_PRUNE --suite stream'
def web  frontend,frontend-tests            "vitest: frontend"                   'cd "$FRONTEND" && rm -rf "$ROOT/.cache/coverage/frontend" && npx vitest run --testTimeout "$VALIDATE_VITEST_TIMEOUT_MS" --coverage.enabled --coverage.reporter=json-summary --coverage.reportsDirectory="$ROOT/.cache/coverage/frontend" && cd "$ROOT" && node scripts/coverage/check-per-file-coverage.mjs $COVERAGE_PRUNE --suite frontend'
# The e2e suite's own checks (frontend/e2e/unit, playwright.unit.config.ts, 7.239.00): offline, no deployment, a few
# seconds (one local page for the pin bridge). They hold the suite to its rules: every spec in one shard group or
# listed with a reason, every MOCK-branching spec in MOCK_SPEC_NAMES, dialogs looked up by name, the latency budgets.
# Run nowhere before 7.239.00, five of them had gone red unseen.
def web  frontend,frontend-tests            "playwright: e2e suite's own checks" 'cd "$FRONTEND/e2e" && npx playwright test -c playwright.unit.config.ts --reporter=line'
# The dev-mock e2e run (7.185.00, scripts/mock-e2e.sh): every MOCK_SPEC_NAMES spec against the mock and Vite it starts on
# OS-chosen 127.0.0.1 ports, and stops; in two passes (7.421.04: the @switched tests on a Vite built as after the
# projects' switch); a lane of its own (one Playwright worker a shard, browser-bound; 8.00.00: three shards side by side
# by default, each its own mock and Vite, about 6 GB in all; MOCK_E2E_SHARDS=1 runs one, about 2.5 GB, MOCK_E2E_SHARDS=<n>
# n). OPT-IN for now: it runs only when asked for by name (`--only e2e-mock`, `--lane e2e`; `--failed` after such a run),
# since a full run takes about 70 min on one shard and its first run had 43 reds in its first 73 tests (CHANGELOG
# 7.185.00); any other run leaves it out (selected() below). Not in CI.
def e2e  e2e-mock                           "e2e: dev mock"                      'cd "$ROOT" && bash scripts/mock-e2e.sh'
# The assistant evals ((B) slice 8, lambda/stream/src/evals/): every case on its recorded model, scored by the rubric.
# Free and seconds long; OPT-IN by name (`--only evals`), in the opt-in lane. The same cases also run in the stream's
# vitest step (src/evals/cases.test.ts). A real-model comparison is only ever an explicit command with a dollar cap:
# `npm run evals -- --real --models <a,b> --cap <usd>` in lambda/stream (src/evals/cli.ts). The step also starts that
# command itself, recorded, and parses its --json output (vitest never runs the built command).
def e2e  evals                              "evals: assistant (recorded)"        'cd "$STREAM" && npx vitest run src/evals && npm run --silent evals -- --json | node -e "JSON.parse(require(\"node:fs\").readFileSync(0, \"utf8\"))"'
# The test lane's orders, for the pool: the synth step and the CDK suite stage frontend/dist; the detector tests read
# the synth cache (.cache/audit/) that the synth step writes, so no two synths write it at once. Nothing else in
# any lane depends on an earlier step of its lane.
AUDIT_SYNTH="audit: py_reachability + py_env_contract + py_iam_contract + py_layers + py_sfn_errors + py_shared_constants + py_doc_refs + clones_struct.py --kind function"
needs "$AUDIT_SYNTH" "vite build: frontend"
needs "audit: detector tests" "vite build: frontend" "$AUDIT_SYNTH"
needs "vitest: CDK app" "vite build: frontend"
# `also_in <lane> <step>`: a step a lane takes besides its own (`--lane <lane>` selects it). The audit lane's steps
# need the vite build; where it runs is set under Selection (the audit lane, or the test lane with the audit lane in it).
also_in() { local s; s="$(step_index "$2")" || exit 2; S_ALSO[$s]="${S_ALSO[$s]} $1"; }
also_in audit "vite build: frontend"
needs "pytest: coverage (shards combined)" "pytest: shard 1/2" "pytest: shard 2/2"

# Code-audit detectors (scripts/audit/, docs/code-audit.md): dead code, renamed clones and re-implemented
# helpers the gates above cannot see. Each exits 0 clean, 1 findings, 2 cannot run, and any non-zero exit
# fails its step. A finding is fixed, or allowlisted WITH a reason in scripts/audit/allowlists/<tool>.json.
# Lanes: the tsc lane finishes minutes before the py, lint and test lanes, so most run there; the slowest,
# ts_reachability, runs at the end of the lint lane, and the synth step in the test lane (above, right
# after the vite build).
# Their groups (audit = every one) let validate-affected.sh run only the detectors whose inputs changed.
def tsc  audit,audit-callers                "audit: py_route_callers"            'cd "$ROOT" && "$PYTHON_BIN" scripts/audit/py_route_callers.py'
def tsc  audit,audit-callers                "audit: py_stored_attrs"             'cd "$ROOT" && "$PYTHON_BIN" scripts/audit/py_stored_attrs.py'
def tsc  audit,audit-patterns               "audit: patterns"                    'cd "$ROOT" && "$PYTHON_BIN" scripts/audit/patterns.py'
def tsc  audit,audit-clones-py              "audit: clones_struct.py"            'cd "$ROOT" && "$PYTHON_BIN" scripts/audit/clones_struct.py'
def tsc  audit,audit-clones-py              "audit: py_dead_params"              'cd "$ROOT" && "$PYTHON_BIN" scripts/audit/py_dead_params.py'
def lint audit,audit-ts                     "audit: ts_reachability"             'cd "$ROOT" && node scripts/audit/ts_reachability.mjs'
def tsc  audit,audit-ts                     "audit: ts_api_callers"              'cd "$ROOT" && node scripts/audit/ts_api_callers.mjs'
def tsc  audit,audit-unions                 "audit: ts_union_members"            'cd "$ROOT" && node scripts/audit/ts_union_members.mjs'
def tsc  audit,audit-locale                 "audit: ts_locale_keys"              'cd "$ROOT" && node scripts/audit/ts_locale_keys.mjs'
def tsc  audit,audit-clones-ts              "audit: clones_struct.mjs"           'cd "$ROOT" && node scripts/audit/clones_struct.mjs'
def tsc  audit,repo                         "audit: stack_outputs"               'cd "$ROOT" && "$PYTHON_BIN" scripts/audit/stack_outputs.py'
def tsc  audit,repo                         "audit: repo_contracts"              'cd "$ROOT" && node scripts/audit/repo_contracts.mjs'
def tsc  audit,repo                         "audit: doc_contract"                'cd "$ROOT" && "$PYTHON_BIN" scripts/audit/doc_contract.py'
def tsc  audit,audit-ts                     "audit: ts_prop_usage"               'cd "$ROOT" && node scripts/audit/ts_prop_usage.mjs'
def tsc  audit,audit-ts                     "audit: ts_css_tokens"               'cd "$ROOT" && node scripts/audit/ts_css_tokens.mjs'
def tsc  audit,audit-ts                     "audit: ts_mock_routes"              'cd "$ROOT" && node scripts/audit/ts_mock_routes.mjs'
def tsc  audit,audit-ts                     "audit: ts_stale_refs"               'cd "$ROOT" && node scripts/audit/ts_stale_refs.mjs'
def tsc  audit,audit-clones-ts              "audit: ts_name_twins"               'cd "$ROOT" && node scripts/audit/ts_name_twins.mjs'
def tsc  audit,audit-ts                     "audit: ts_query_keys"               'cd "$ROOT" && node scripts/audit/ts_query_keys.mjs'
# The detectors' own tests and lint (root package.json test:audit / lint:audit), and a check that every
# detector run-all.sh discovers has a step above, so a new detector cannot land outside the gate.
def tsc  audit,audit-tools                  "audit: detector lint (ruff + pyright)" 'cd "$CDK" && ruff check --config ruff.toml ../scripts/audit && cd "$ROOT" && npx pyright --pythonpath "$PYTHON_BIN" -p scripts/audit/pyrightconfig.json'
def tsc  audit,audit-tools                  "audit: every detector has a step"   'cd "$ROOT" && missing="" && defs="$(grep "^def " scripts/validate.sh)" && for d in $(bash scripts/audit/run-all.sh --list); do grep -qF "$d" <<<"$defs" || missing="$missing $d"; done && [ -z "$missing" ] || { echo "detectors with no scripts/validate.sh step:$missing"; exit 1; }'

# ---- Selection ----
# The lane each step is defined in: --lane selects by it, also after --serial / --pytest-first move steps.
S_HOME=("${S_LANE[@]}")
CI_SPLIT_LANES="py1 py2 pycov"   # the lanes of CI's pytest split, opt-in by name (above)
selected() {  # step index -> 0 when it runs in this invocation
  local want have
  if [[ -n "$LANE_ONLY" ]]; then
    local in_lane=1
    for want in ${LANE_ONLY//,/ }; do [[ "$want" == "${S_HOME[$1]}" || " ${S_ALSO[$1]} " == *" $want "* ]] && in_lane=0; done
    [[ "$in_lane" -eq 0 ]] || return 1
  fi
  if [[ "$FAILED_ONLY" -eq 1 ]]; then
    grep -qxF "${S_NAME[$1]}" <<<"$RERUN" || return 1
  fi
  # (8.00.00) CI's pytest split: only a run that names its lane (or --failed after one) takes a step of it
  if [[ " $CI_SPLIT_LANES " == *" ${S_HOME[$1]} "* && "$FAILED_ONLY" -eq 0 && ",$LANE_ONLY," != *",${S_HOME[$1]},"* ]]; then
    return 1
  fi
  # (7.185.00) the opt-in lane: only a run that names it (its lane or a group of its), or --failed after one, takes it
  if [[ "${S_HOME[$1]}" == e2e && "$FAILED_ONLY" -eq 0 && ",$LANE_ONLY," != *,e2e,* ]]; then
    local named=1
    for want in ${ONLY//,/ }; do
      for have in ${S_GROUPS[$1]//,/ }; do [[ "$want" == "$have" ]] && named=0; done
    done
    [[ "$named" -eq 0 ]] || return 1
  fi
  [[ -z "$ONLY" ]] && return 0
  for want in ${ONLY//,/ }; do
    for have in ${S_GROUPS[$1]//,/ }; do [[ "$want" == "$have" ]] && return 0; done
  done
  return 1
}
if [[ -n "$ONLY" ]]; then
  for want in ${ONLY//,/ }; do
    case "$want" in python|frontend|cdk|stream|tenets|commit|python-static|frontend-static|cdk-static|stream-static|python-tests|frontend-tests|cdk-tests|stream-tests|bridge|repo|codeql|audit|audit-py-synth|audit-callers|audit-patterns|audit-clones-py|audit-clones-ts|audit-ts|audit-unions|audit-locale|audit-tools|e2e-mock|evals) ;; *) printf 'validate: unknown group %s\n' "$want" >&2; exit 2 ;; esac
  done
fi
# --failed: the step names whose last status was not ok, from the newest earlier run's timings.tsv. That run's own
# selection is the scope: a step it did not select is not re-run, and a narrower run in between (an --only of one
# group) is the newest one, so it hides the failures of the full run before it. Steps that passed stay passed only as far as the
# fix did not touch them: the full run before the push is still the gate.
LOG_ROOT="${VALIDATE_LOG_ROOT:-$ROOT/.cache/validate/logs}"
RERUN=""
INCR_KEEP_FULL=""   # steps an incremental run still runs in full (the shards a failed combine needs)
# The newest earlier real run (a dry run, marker file `dry-run`, never counts, outside a dry run itself): --failed's
# scope, and in incremental mode the junit / JSON reports whose failed tests run first. An interrupted run writes no
# timings.tsv, so the run before it is used.
newest_run() {
  local t
  while IFS= read -r t; do
    [[ -e "${t%/timings.tsv}/dry-run" && "$DRY_RUN" -eq 0 ]] && continue
    printf '%s' "${t%/timings.tsv}"; return 0
  done < <(ls -1t "$LOG_ROOT"/*/timings.tsv 2>/dev/null || true)
}
LAST_RUN=""
[[ "$FAILED_ONLY" -eq 1 || "$INCREMENTAL" -eq 1 ]] && LAST_RUN="$(newest_run)"
if [[ "$FAILED_ONLY" -eq 1 ]]; then
  # the banner below names the run and its age.
  if [[ -z "$LAST_RUN" ]]; then
    printf 'validate: --failed needs an earlier run (none under %s)\n' "$LOG_ROOT" >&2; exit 2
  fi
  # A step skipped as unchanged (incremental mode) passed as far as this re-run is concerned.
  RERUN="$(awk -F'\t' '$1 != "ok" && $1 != "skipped" { print $4 }' "$LAST_RUN/timings.tsv")"
  # (8.00.00) The combine judges only data both shards stamped with the tree now (scripts/pytest-suite.sh): re-running
  # it after it failed itself (its coverage gate) re-runs both shards first, in full, so a fix never meets a shard's
  # data of before it. After a failed shard only that shard re-runs (its failed tests, then the affected ones), and the
  # combine judges only when both shards' data is of this tree.
  if grep -qxF "pytest: coverage (shards combined)" <<<"$RERUN" && ! grep -qE '^pytest: shard [12]/2$' <<<"$RERUN"; then
    RERUN="$(printf '%s\n' "$RERUN" "pytest: shard 1/2" "pytest: shard 2/2" | awk '!seen[$0]++')"
    INCR_KEEP_FULL=$'pytest: shard 1/2\npytest: shard 2/2'
  fi
  if [[ -z "$RERUN" ]]; then
    printf 'validate: every step of the last run (%s) passed; nothing to re-run\n' "$LAST_RUN"; exit 0
  fi
  AGE_MIN="$(node -e 'console.log(Math.floor((Date.now() - require("fs").statSync(process.argv[1]).mtimeMs) / 60000))' "$LAST_RUN/timings.tsv")"
  printf 'validate: re-running the %s step(s) that did not pass in %s (finished %s min ago)\n' "$(printf '%s\n' "$RERUN" | wc -l | tr -d ' ')" "$LAST_RUN" "$AGE_MIN"
fi
if [[ -n "$LANE_ONLY" ]]; then
  for want in ${LANE_ONLY//,/ }; do
    case "$want" in py|py1|py2|pycov|tsc|lint|test|audit|web|sec|e2e) ;; *) printf 'validate: unknown lane %s\n' "$want" >&2; exit 2 ;; esac
  done
fi
if [[ "$LIST" -eq 1 ]]; then
  for i in "${!S_NAME[@]}"; do
    selected "$i" && printf '%-5s %-42s %s\n' "${S_LANE[$i]}" "${S_GROUPS[$i]}" "${S_NAME[$i]}"
  done
  exit 0
fi
[[ "$SERIAL" -eq 1 ]] && for i in "${!S_LANE[@]}"; do S_LANE[$i]=serial; done
# The combine reads the data the shards write: run with them in lanes (no pool, which orders them by `needs`), the three
# share the combine's lane, where they run in their order (shard 1, shard 2, combine), so it never reads an earlier
# run's data or a shard's unfinished one.
COMBINE="$(step_index "pytest: coverage (shards combined)")"
if [[ "$POOL_JOBS" -le 1 && "$SERIAL" -eq 0 ]] && selected "$COMBINE"; then
  for i in "${!S_NAME[@]}"; do
    if [[ "${S_HOME[$i]}" == py1 || "${S_HOME[$i]}" == py2 ]]; then S_LANE[$i]="${S_HOME[$COMBINE]}"; fi
  done
fi
# The audit lane (8.00.00, CI's split of the test lane): its steps and the CDK suite stage frontend/dist, which the vite
# build writes. Named without the test lane (CI's audit job), the lane runs the vite build first itself (also_in above);
# in every other run without the pool, its steps run in the test lane, in their order (the build, the synth, the
# detector tests, then the vitest suites), so no step reads a frontend/dist that another lane's build is rewriting.
if [[ "$POOL_JOBS" -le 1 && "$SERIAL" -eq 0 ]]; then
  if [[ -z "$LANE_ONLY" || ",$LANE_ONLY," == *,test,* ]]; then
    for i in "${!S_NAME[@]}"; do [[ "${S_HOME[$i]}" == audit ]] && S_LANE[$i]=test; done
  else
    for i in "${!S_NAME[@]}"; do
      for want in ${LANE_ONLY//,/ }; do [[ " ${S_ALSO[$i]} " == *" $want "* ]] && S_LANE[$i]="$want"; done
    done
  fi
fi
# --pytest-first: the pytest step gets a lane of its own that runs to the end before any other lane starts.
# Why (5.55.01): some tests bound their own CPU time (docs/coverage-gate.md), and on CI's 4-vCPU runner the
# four other lanes running beside pytest pushed one of them over its bound. Run alone, nothing competes.
FIRST_LANE=first
if [[ "$PYTEST_FIRST" -eq 1 ]]; then
  for i in "${!S_NAME[@]}"; do [[ "${S_NAME[$i]}" == pytest ]] && S_LANE[$i]="$FIRST_LANE"; done
fi
# ---- Incremental mode (8.00.00; scripts/lib/incremental.sh) ----
# --failed and --incremental: the test steps get their incremental commands (failed tests first, then the affected ones,
# untraced); S_FULL keeps each step's full command for the fallbacks (no green run yet, a setting every test reads). A
# run without them (VALIDATE_MODE=full) keeps every command; locally a vitest suite also writes its JSON report. The
# state is recorded locally only: never on CI, and in a dry run only into a VALIDATE_STATE_DIR given by hand (tests).
# shellcheck source=lib/incremental.sh
. "$ROOT/scripts/lib/incremental.sh"
VALIDATE_MODE=full
[[ "$INCREMENTAL" -eq 1 ]] && VALIDATE_MODE=incremental
[[ "$FAILED_ONLY" -eq 1 ]] && VALIDATE_MODE=failed
INCR_RECORD=0
if [[ -z "${GITHUB_ACTIONS:-}" ]]; then
  if [[ "$DRY_RUN" -eq 0 ]]; then INCR_RECORD=1
  # A dry run's no-op steps "pass" on any tree: it records only into a folder a test names, never the real state.
  elif [[ -n "${VALIDATE_DRY_RUN_STATE:-}" ]]; then INCR_RECORD=1; VALIDATE_STATE_DIR="$VALIDATE_DRY_RUN_STATE"
  fi
fi
VALIDATE_STATE_DIR="${VALIDATE_STATE_DIR:-$ROOT/.cache/validate/incremental}"
VALIDATE_LAST_RUN="$LAST_RUN"
export VALIDATE_MODE VALIDATE_STATE_DIR VALIDATE_LAST_RUN
S_FULL=(); S_DEF=("${S_CMD[@]}")
for i in "${!S_CMD[@]}"; do
  S_FULL[$i]="$(incr_full_command "${S_NAME[$i]}" "${S_CMD[$i]}")"
  if [[ "$VALIDATE_MODE" == full ]] || grep -qxF "${S_NAME[$i]}" <<<"$INCR_KEEP_FULL"; then
    S_CMD[$i]="${S_FULL[$i]}"
  else
    S_CMD[$i]="$(incr_command "${S_NAME[$i]}" "${S_CMD[$i]}")"
  fi
done
# VALIDATE_LIST_COMMANDS=defined|effective: print each selected step's command as defined above, or as this run would
# run it, `name<TAB>command`, and exit (scripts/validate.test.mjs holds a run without the flags to its defined commands).
if [[ -n "${VALIDATE_LIST_COMMANDS:-}" ]]; then
  for i in "${!S_NAME[@]}"; do
    selected "$i" || continue
    if [[ "$VALIDATE_LIST_COMMANDS" == defined ]]; then printf '%s\t%s\n' "${S_NAME[$i]}" "${S_DEF[$i]}"
    else printf '%s\t%s\n' "${S_NAME[$i]}" "${S_CMD[$i]}"; fi
  done
  exit 0
fi
# --dry-run: the same scheduling, lanes and report, with every command replaced by a no-op (tests the runner).
# VALIDATE_DRY_RUN_FAIL=<step name> makes that one step exit 1 instead, so a test can drive the failure paths.
# VALIDATE_DRY_RUN_CMD replaces the no-op (it sees the step's name in $VALIDATE_STEP): a test of the pool records
# when each step starts and ends with it.
if [[ "$DRY_RUN" -eq 1 ]]; then
  for i in "${!S_CMD[@]}"; do
    if [[ "${S_NAME[$i]}" == "${VALIDATE_DRY_RUN_FAIL:-}" ]]; then S_CMD[$i]="${VALIDATE_DRY_RUN_CMD:-:}; exit 1"; else S_CMD[$i]="${VALIDATE_DRY_RUN_CMD:-:}"; fi
  done
fi

# ---- Run ----
LOG_DIR="${VALIDATE_LOG_DIR:-$LOG_ROOT/$(date +%Y%m%d-%H%M%S)}"
# RAM (VOC_VALIDATE_RAM, scripts/validate-ram.sh): the caches' links are made (or mended after a reboot) before
# anything writes them; a dry run touches nothing. Every step's TMPDIR (the CDK synths' asset staging, pytest's
# tmp_path) is a folder of this run's own in RAM, removed when the run ends.
RAM_DIR=""
case "${VOC_VALIDATE_RAM:-}" in
  off) ;;
  '') if [[ "$POOL_JOBS" -gt 1 && -d /dev/shm && -w /dev/shm ]]; then RAM_DIR="/dev/shm/voc-validate-$(id -u)"; fi ;;
  *) RAM_DIR="$VOC_VALIDATE_RAM" ;;
esac
RAM_NOTE="caches on disk"
RAM_TMP=""
if [[ "$DRY_RUN" -eq 0 ]]; then
  RAM_TREE="$(bash "$ROOT/scripts/validate-ram.sh" "$ROOT" "$RAM_DIR")" || { echo "validate: RAM setup failed; the caches stay where they are" >&2; RAM_TREE=""; }
  # The run's own TMPDIR, t/<pid> in the private folder validate-ram.sh made and checked (it first removes those of
  # runs killed outright, which never ran their EXIT trap). Short on purpose, no longer than a Mac's: a Unix socket's
  # path has 108 bytes at most, and a test reads a check's output cut at a fixed width with this path in it
  # (benchmark/test/test_runner.py: a longer TMPDIR moves the cut).
  [[ -z "$RAM_TREE" ]] || RAM_TMP="$(bash "$ROOT/scripts/validate-ram.sh" --run-tmp "$RAM_DIR" "$$")" || RAM_TMP=""
  if [[ -n "$RAM_TMP" ]]; then
    # The synths of the audit (scripts/audit/py_assembly.py) keep the system's temp folder: py_layers' verdict
    # depends on the order the synth's output folder lists its templates, and tmpfs lists them in another order than
    # the disk (a false finding; see CHANGELOG 7.40.01). Those steps run with TMPDIR="$VALIDATE_DISK_TMPDIR".
    VALIDATE_DISK_TMPDIR="${TMPDIR:-/tmp}"; export VALIDATE_DISK_TMPDIR
    TMPDIR="$RAM_TMP"; export TMPDIR
    trap 'bash "$ROOT/scripts/validate-ram.sh" --remove "$RAM_TMP"' EXIT
    RAM_NOTE="caches and TMPDIR in RAM ($RAM_TREE)"
  elif [[ -n "$RAM_TREE" ]]; then
    RAM_NOTE="caches in RAM ($RAM_TREE), TMPDIR on disk"
  else
    RAM_DIR=""
  fi
elif [[ -n "$RAM_DIR" ]]; then
  RAM_NOTE="caches in RAM ($RAM_DIR, not touched by a dry run)"
fi
mkdir -p "$LOG_DIR"
VALIDATE_RUN="$LOG_DIR"; export VALIDATE_RUN   # the run's id for its steps (scripts/pytest-suite.sh, outside git)
[[ "$DRY_RUN" -eq 1 ]] || mkdir -p "$TSC_CACHE"   # a dry run needs no build info (and leaves a dangling link be)
[[ "$DRY_RUN" -eq 1 ]] && : > "$LOG_DIR/dry-run"   # --failed ignores dry runs (outside a dry run itself)
# VALIDATE_SAMPLE=1 (off by default): scripts/validate-sampler.mjs writes the machine's available memory, swap in use,
# live vitest workers and 1-minute load to $LOG_DIR/samples.tsv every VALIDATE_SAMPLE_SECONDS (default 5), read-only,
# so a worker that dies as it starts can be matched to what was left at that moment. It is stopped before the report,
# and stops by itself if this run is killed. (A dry run samples too: it reads only, and its tests use one.)
SAMPLER_PID=""
if [[ "${VALIDATE_SAMPLE:-0}" = 1 ]]; then
  node "$ROOT/scripts/validate-sampler.mjs" "$LOG_DIR/samples.tsv" "${VALIDATE_SAMPLE_SECONDS:-5}" --parent "$$" &
  SAMPLER_PID=$!
fi
RESULTS="$LOG_DIR/results.tsv"   # index \t exit code \t seconds
STARTED="$LOG_DIR/started.tsv"   # index
: > "$RESULTS"; : > "$STARTED"
step_log() { printf '%s/%02d-%s.log' "$LOG_DIR" "$1" "$(printf '%s' "${S_NAME[$1]}" | tr -cs 'A-Za-z0-9' '-' | sed 's/-$//')"; }
exec 3>&1   # progress lines go to the console from every lane
SKIPPED="$LOG_DIR/skipped.tsv"   # index: a step skipped as unchanged (incremental mode)
: > "$SKIPPED"
INCR_MJS_CLI="$ROOT/scripts/lib/incremental.mjs"
last_status() {  # step name -> its status in the last run (FAIL, ok, stopped, not-run, skipped; empty when absent)
  [[ -n "$LAST_RUN" && -f "$LAST_RUN/timings.tsv" ]] || return 0
  awk -F'\t' -v n="$1" '$4 == n { print $1; exit }' "$LAST_RUN/timings.tsv"
}

run_step() {  # lane label, step index -> the step's exit code; its result line in $RESULTS
  local lane="$1" i="$2" rc t0 dur tree="" note since extra=""
  note="$(printf '%s/%02d.note' "$LOG_DIR" "$i")"
  printf '%s\n' "$i" >> "$STARTED"
  # The tree the step runs on (before it starts: what it tests), for its green record and an incremental selection.
  if [[ "$INCR_RECORD" -eq 1 ]] && incr_is_tracked "${S_NAME[$i]}"; then
    tree="$(printf '%s/.tree-%02d.tsv' "$LOG_DIR" "$i")"
    node "$INCR_MJS_CLI" manifest "$ROOT" "$tree" 2>/dev/null || tree=""
    if incr_is_skippable "${S_NAME[$i]}"; then extra="$(incr_extra "${S_NAME[$i]}")"; fi
  fi
  if [[ "$VALIDATE_MODE" != full && -n "$tree" ]] && incr_is_skippable "${S_NAME[$i]}" \
    && since="$(node "$INCR_MJS_CLI" unchanged "$VALIDATE_STATE_DIR" "${S_NAME[$i]}" "$tree" "$extra")"; then
    printf 'skipped: its inputs are as on its last green run (%s)\n' "$since" > "$(step_log "$i")"
    printf '%s\n' "$i" >> "$SKIPPED"
    printf '%s\t0\t0\n' "$i" >> "$RESULTS"
    printf '%s  [%-6s] skip   %s (unchanged since %s)\n' "$(date +%T)" "$lane" "${S_NAME[$i]}" "$(basename "$since")" >&3
    return 0
  fi
  printf '%s  [%-6s] start  %s\n' "$(date +%T)" "$lane" "${S_NAME[$i]}" >&3
  t0=$(date +%s)
  rc=0
  VALIDATE_STEP="${S_NAME[$i]}" VALIDATE_STEP_MANIFEST="$tree" VALIDATE_STEP_NOTE="$note" \
    VALIDATE_STEP_FULL_CMD="${S_FULL[$i]}" VALIDATE_STEP_LAST_STATUS="$(last_status "${S_NAME[$i]}")" \
    bash -euo pipefail -c "${S_CMD[$i]}" > "$(step_log "$i")" 2>&1 < /dev/null || rc=$?
  dur=$(( $(date +%s) - t0 ))
  printf '%s\t%s\t%s\n' "$i" "$rc" "$dur" >> "$RESULTS"
  if [[ "$rc" -ne 0 ]]; then
    printf '%s  [%-6s] FAIL   %s (%ss, exit %s)%s\n' "$(date +%T)" "$lane" "${S_NAME[$i]}" "$dur" "$rc" "$(note_of "$note")" >&3
    return "$rc"
  fi
  if [[ -n "$tree" ]]; then   # it passed on that tree
    node "$INCR_MJS_CLI" record "$VALIDATE_STATE_DIR" "${S_NAME[$i]}" "$tree" "$LOG_DIR" "$extra" >/dev/null 2>&1 || true
    if [[ "$VALIDATE_MODE" == full ]]; then VALIDATE_RUN="$LOG_DIR" incr_record_counts "${S_NAME[$i]}" || true; fi
  fi
  printf '%s  [%-6s] ok     %s (%ss)%s\n' "$(date +%T)" "$lane" "${S_NAME[$i]}" "$dur" "$(note_of "$note")" >&3
}
note_of() { [[ -s "$1" ]] && printf ' — %s' "$(head -n 1 "$1")" || true; }
run_lane() {
  local lane="$1" i
  for i in "${!S_NAME[@]}"; do
    [[ "${S_LANE[$i]}" == "$lane" ]] && selected "$i" || continue
    run_step "$lane" "$i" || return 1
  done
}

tree_pids() {  # a pid, then every descendant (parents before children)
  local child
  printf '%s\n' "$1"
  for child in $(pgrep -P "$1" 2>/dev/null || true); do tree_pids "$child"; done
}
kill_tree() {  # a lane and every process it started (never anything else)
  # The whole tree is listed first, then killed lane-first, so a lane cannot record its dying
  # step as a failure of its own.
  local p
  for p in $(tree_pids "$1"); do kill "$p" 2>/dev/null || true; done
}

# ---- The pool (VOC_VALIDATE_JOBS > 1) ----
# Order: the longest chain first. A step's weight is its duration in the newest earlier real run it passed in (of the
# last 20; a narrow run such as --only tenets does not hide the others; 0 when unknown)
# plus the heaviest weight among the steps that need it, so the vite build (2 s) that three long steps wait for
# starts at once. Ties keep the definition order. Prints the step indexes in start order.
pool_order() {
  local i d runs=() w=() below=()
  while IFS= read -r t; do   # the 20 newest real runs, newest first: a step's weight is its newest passed duration
    [[ -e "${t%/timings.tsv}/dry-run" ]] && continue
    [[ "${t%/timings.tsv}" == "$LOG_DIR" ]] && continue
    runs+=("$t"); [[ "${#runs[@]}" -ge 20 ]] && break
  done < <(ls -1t "$LOG_ROOT"/*/timings.tsv 2>/dev/null || true)
  for i in "${!S_NAME[@]}"; do below[$i]=0; done
  for (( i = ${#S_NAME[@]} - 1; i >= 0; i-- )); do
    d=0
    [[ "${#runs[@]}" -gt 0 ]] && d="$(awk -F'\t' -v n="${S_NAME[$i]}" '$1 == "ok" && $4 == n && $2 ~ /^[0-9]+$/ { print $2; exit }' "${runs[@]}")"
    w[$i]=$(( ${d:-0} + below[$i] ))
    for d in ${S_NEEDS[$i]}; do [[ "${w[$i]}" -gt "${below[$d]}" ]] && below[$d]="${w[$i]}"; done
  done
  for i in "${!S_NAME[@]}"; do
    if [[ "${S_LANE[$i]}" != "$FIRST_LANE" ]] && selected "$i"; then printf '%s %s\n' "${w[$i]}" "$i"; fi
  done | sort -k1,1nr -k2,2n | awk '{ print $2 }'
}
# Runs every selected step (but a --pytest-first one, already run) as its own job, at most $POOL_JOBS at once; a
# step starts once every step it needs (that this run selected) passed, and is not-run when one of them did not.
# Fail fast as the lanes: the first failure stops the running jobs and starts no other (--keep-going: no stop).
# Sets FAILED and STOPPED; the report reads $RESULTS and $STARTED as for the lanes.
run_pool() {
  local order=() i d k ready running=0 left st=() pid=()
  order=($(pool_order))
  left=${#order[@]}
  for i in "${order[@]}"; do st[$i]=wait; done
  PIDS=()
  trap 'stop_all; exit 130' INT TERM
  while [[ "$left" -gt 0 || "$running" -gt 0 ]]; do
    for i in "${order[@]}"; do   # reap
      [[ "${st[$i]}" == run ]] || continue
      kill -0 "${pid[$i]}" 2>/dev/null && continue
      rc=0; wait "${pid[$i]}" || rc=$?
      running=$(( running - 1 ))
      PIDS=(); for k in "${order[@]}"; do [[ "${st[$k]}" == run && "$k" != "$i" ]] && PIDS+=("${pid[$k]}"); done
      if [[ "$rc" -eq 0 ]]; then st[$i]=ok; continue; fi
      st[$i]=bad; FAILED=1
      if [[ "$FAIL_FAST" -eq 1 && "$STOPPED" -eq 0 && ( "$left" -gt 0 || "$running" -gt 0 ) ]]; then
        STOPPED=1; STOP_CAUSE="$i"; left=0
        printf '%s  validate: %s failed; stopping the other jobs (--keep-going to let them finish)\n' "$(date +%T)" "${S_NAME[$i]}"
        stop_all
      fi
    done
    [[ "$STOPPED" -eq 1 ]] && left=0
    for i in "${order[@]}"; do   # start
      [[ "$left" -gt 0 && "$running" -lt "$POOL_JOBS" ]] || break
      [[ "${st[$i]}" == wait ]] || continue
      ready=1
      for d in ${S_NEEDS[$i]}; do
        case "${st[$d]:-}" in
          ''|ok) ;;                 # not selected in this run, or passed
          bad|skip) ready=skip ;;   # a step it needs did not pass: it does not run (reported not-run)
          *) [[ "$ready" == skip ]] || ready=0 ;;
        esac
      done
      if [[ "$ready" == skip ]]; then st[$i]=skip; left=$(( left - 1 )); continue; fi
      [[ "$ready" -eq 1 ]] || continue
      run_step "${S_LANE[$i]}" "$i" &
      pid[$i]=$!; st[$i]=run; running=$(( running + 1 )); left=$(( left - 1 ))
      PIDS=(); for k in "${order[@]}"; do [[ "${st[$k]}" == run ]] && PIDS+=("${pid[$k]}"); done
    done
    if [[ "$left" -gt 0 && "$running" -eq 0 ]]; then   # cannot happen (a step's needs come first in the order)
      printf 'validate: pool: %s step(s) left with nothing running\n' "$left" >&2; FAILED=1; break
    fi
    [[ "$left" -gt 0 || "$running" -gt 0 ]] && sleep 0.2
  done
  trap - INT TERM
}

LANES=()
HAS_FIRST=0
for lane in $(printf '%s\n' "${S_LANE[@]}" | awk '!seen[$0]++'); do
  for i in "${!S_NAME[@]}"; do
    if [[ "${S_LANE[$i]}" == "$lane" ]] && selected "$i"; then
      if [[ "$lane" == "$FIRST_LANE" ]]; then HAS_FIRST=1; else LANES+=("$lane"); fi
      break
    fi
  done
done
if [[ "${#LANES[@]}" -eq 0 && "$HAS_FIRST" -eq 0 ]]; then
  printf 'validate: no step matches%s%s\n' "${ONLY:+ --only $ONLY}" "${LANE_ONLY:+ --lane $LANE_ONLY}" >&2; exit 2
fi
T_ALL=$(date +%s)
FIRST_NOTE=""; [[ "$HAS_FIRST" -eq 1 ]] && FIRST_NOTE=" after pytest alone"
COVERAGE_NOTE="coverage baseline strict (CI)"; [[ -n "$COVERAGE_PRUNE" ]] && COVERAGE_NOTE="coverage baseline: graduated rows pruned (local)"
if [[ "$POOL_JOBS" -gt 1 ]]; then
  printf 'validate: pool of %s jobs%s, pytest workers %s, %s, %s, logs in %s\n' "$POOL_JOBS" "$FIRST_NOTE" "$VALIDATE_PYTEST_WORKERS" "$RAM_NOTE" "$COVERAGE_NOTE" "$LOG_DIR"
else
  printf 'validate: %s lane(s) [%s]%s, pytest workers %s, %s%s, logs in %s\n' "${#LANES[@]}" "${LANES[*]:-}" "$FIRST_NOTE" "$VALIDATE_PYTEST_WORKERS" "$COVERAGE_NOTE" "${RAM_DIR:+, $RAM_NOTE}" "$LOG_DIR"
fi
PIDS=(); DONE=()
stop_all() { local p; for p in "${PIDS[@]+"${PIDS[@]}"}"; do kill_tree "$p"; done; }   # bash 3.2 + set -u: empty-safe
FAILED=0; STOPPED=0; STOP_CAUSE=""   # the pool's step whose failure stopped the run: never "stopped" itself
if [[ "$HAS_FIRST" -eq 1 ]]; then
  run_lane "$FIRST_LANE" &
  PIDS+=("$!")
  trap 'stop_all; exit 130' INT TERM
  rc=0; wait "${PIDS[0]}" || rc=$?
  trap - INT TERM
  PIDS=()
  if [[ "$rc" -ne 0 ]]; then
    FAILED=1
    if [[ "$FAIL_FAST" -eq 1 && "${#LANES[@]}" -gt 0 ]]; then
      printf '%s  validate: pytest failed; the other lanes do not start (--keep-going to run them anyway)\n' "$(date +%T)"
      LANES=()
    fi
  fi
fi
if [[ "$POOL_JOBS" -gt 1 && "${#LANES[@]}" -gt 0 ]]; then
  run_pool
else
for lane in "${LANES[@]+"${LANES[@]}"}"; do
  run_lane "$lane" &
  PIDS+=("$!"); DONE+=(0)
done
trap 'stop_all; exit 130' INT TERM

remaining=${#PIDS[@]}
while [[ "$remaining" -gt 0 ]]; do
  for k in "${!PIDS[@]}"; do
    [[ "${DONE[$k]}" -eq 0 ]] || continue
    kill -0 "${PIDS[$k]}" 2>/dev/null && continue
    rc=0; wait "${PIDS[$k]}" || rc=$?
    DONE[$k]=1; remaining=$(( remaining - 1 ))
    if [[ "$rc" -ne 0 ]]; then
      FAILED=1
      if [[ "$FAIL_FAST" -eq 1 && "$STOPPED" -eq 0 && "$remaining" -gt 0 ]]; then
        STOPPED=1
        printf '%s  validate: lane %s failed; stopping the other lanes (--keep-going to let them finish)\n' "$(date +%T)" "${LANES[$k]}"
        stop_all
      fi
    fi
  done
  [[ "$remaining" -gt 0 ]] && sleep 1
done
trap - INT TERM
fi
TOTAL=$(( $(date +%s) - T_ALL ))
if [[ -n "$SAMPLER_PID" ]]; then kill "$SAMPLER_PID" 2>/dev/null || true; wait "$SAMPLER_PID" 2>/dev/null || true; fi

# ---- Report ----
result_of() { awk -F'\t' -v i="$1" '$1 == i { print $2 "\t" $3 }' "$RESULTS"; }
printf '\n%-8s %6s  %-6s %s\n' STATUS SECONDS LANE STEP
for i in "${!S_NAME[@]}"; do
  selected "$i" || continue
  r="$(result_of "$i")"
  if [[ -n "$r" ]]; then
    rc="${r%%$'\t'*}"; dur="${r##*$'\t'}"
    if [[ "$rc" -eq 0 ]] && grep -qx "$i" "$SKIPPED"; then status=skipped
    elif [[ "$rc" -eq 0 ]]; then status=ok
    elif [[ "$STOPPED" -eq 1 && "$i" != "$STOP_CAUSE" && ( "$rc" -eq 143 || "$rc" -eq 137 ) ]]; then status=stopped
    else status=FAIL
    fi
  elif grep -qx "$i" "$STARTED"; then status=stopped; dur=-
  else status=not-run; dur=-
  fi
  printf '%-8s %6s  %-6s %s\n' "$status" "$dur" "${S_LANE[$i]}" "${S_NAME[$i]}"
  printf '%s\t%s\t%s\t%s\n' "$status" "$dur" "${S_LANE[$i]}" "${S_NAME[$i]}" >> "$LOG_DIR/timings.tsv"
done
printf '%-8s %6s  wall clock\n' total "$TOTAL"
# A local run may have deleted graduated coverage-baseline rows (--prune-graduated): say so where it is read, at the
# end. Read from THIS run's step logs (the line check-per-file-coverage.mjs prints when it deletes), not from git.
PRUNED="$(awk '/graduated row\(s\) from/ { keep = 1; print; next } keep && /^  / { print; next } { keep = 0 }' "$LOG_DIR"/*.log 2>/dev/null || true)"
if [[ -n "$PRUNED" ]]; then
  printf '\nvalidate: COMMIT the pruned coverage baseline (CI fails without it):\n%s\n' "$PRUNED"
fi
# Incremental mode: what each test step ran, what was skipped, and that this was not the gate.
if [[ "$VALIDATE_MODE" != full ]]; then
  printf '\nvalidate: incremental (%s):\n' "$([[ "$VALIDATE_MODE" == failed ]] && echo "--failed" || echo "--incremental")"
  for i in "${!S_NAME[@]}"; do
    selected "$i" || continue
    n="$(printf '%s/%02d.note' "$LOG_DIR" "$i")"
    if [[ -s "$n" ]]; then printf '  %s: %s\n' "${S_NAME[$i]}" "$(head -n 1 "$n")"
    elif grep -qx "$i" "$SKIPPED"; then printf '  %s: skipped (%s)\n' "${S_NAME[$i]}" "$(head -n 1 "$(step_log "$i")")"
    fi
  done
  printf 'validate: incremental: run the full gate (CI does) before merging\n'
fi

if [[ "$FAILED" -ne 0 ]]; then
  while IFS=$'\t' read -r i rc _dur; do
    [[ "$rc" -eq 0 ]] && continue
    [[ "$STOPPED" -eq 1 && "$i" != "$STOP_CAUSE" && ( "$rc" -eq 143 || "$rc" -eq 137 ) ]] && continue   # stopped, not failed
    log="$(step_log "$i")"
    printf '\n======== FAILED: %s (exit %s) — last 80 lines of %s ========\n' "${S_NAME[$i]}" "$rc" "$log"
    tail -n 80 "$log"
    printf '======== end of %s ========\n' "${S_NAME[$i]}"
  done < "$RESULTS"
  printf '\nvalidate: FAILED (logs in %s)\n' "$LOG_DIR"
  exit 1
fi
printf '\nvalidate: every gate passed (logs in %s)\n' "$LOG_DIR"
