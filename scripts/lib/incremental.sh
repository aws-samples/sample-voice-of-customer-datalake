# shellcheck shell=bash
# The incremental local gate (8.00.00), sourced by scripts/validate.sh, scripts/pytest-suite.sh and
# scripts/lib/vitest-incremental.sh. `validate.sh --failed` and `--incremental` re-run only what failed or changed since
# a step's last green run; a run without them (and CI, always) keeps every step's command and check as defined in
# validate.sh. State: $VALIDATE_STATE_DIR (default .cache/validate/incremental, per worktree; scripts/lib/incremental.mjs).
#
# The steps whose last green tree is recorded (locally, never on CI): the test suites (for the selection) and the slow
# static steps that a run in incremental mode skips while their inputs are unchanged.
INCR_SELECTING_STEPS=$'pytest\npytest: shard 1/2\npytest: shard 2/2\nvitest: CDK app\nvitest: stream Lambda\nvitest: frontend'
INCR_SKIPPABLE_STEPS=$'codeql: security and quality\naudit: detector tests\naudit: py_reachability + py_env_contract + py_iam_contract + py_layers + py_sfn_errors + py_shared_constants + py_doc_refs + clones_struct.py --kind function'

incr_is_selecting() { grep -qxF "$1" <<<"$INCR_SELECTING_STEPS"; }
incr_is_skippable() { grep -qxF "$1" <<<"$INCR_SKIPPABLE_STEPS"; }
incr_is_tracked() { incr_is_selecting "$1" || incr_is_skippable "$1"; }

# What else decides a skippable step's result besides its input files (so a new CodeQL CLI reruns it).
incr_extra() {
  case "$1" in
    codeql:*)
      # The CLI's own path names its version (Homebrew: …/Caskroom/codeql/<version>/…).
      local bin real=""
      bin="$(command -v codeql 2>/dev/null || true)"
      [[ -z "$bin" ]] || real="$(readlink "$bin" 2>/dev/null || printf '%s' "$bin")"
      printf 'codeql %s langs %s\n' "$real" "${CODEQL_LANGS:-}" ;;
    *) printf '' ;;
  esac
}

# The vitest suite a step name runs: cdk | stream | frontend (none for any other step).
incr_vitest_suite() {
  case "$1" in
    "vitest: CDK app") echo cdk ;;
    "vitest: stream Lambda") echo stream ;;
    "vitest: frontend") echo frontend ;;
    *) return 1 ;;
  esac
}

# A local full run's command for a step: the defined one, but a vitest suite also writes vitest's own JSON report of
# the run into the run's log folder (`--reporter=default` keeps the console output as it is), so a later --failed
# reruns its failed files first. Every other step, and every step on CI, keeps its command unchanged.
incr_full_command() {  # step name, command
  local suite
  if [[ -z "${GITHUB_ACTIONS:-}" ]] && suite="$(incr_vitest_suite "$1")"; then
    printf '%s' "${2/npx vitest run /npx vitest run --reporter=default --reporter=json --outputFile.json=\"\$VALIDATE_RUN/vitest-$suite.json\" }"
  else
    printf '%s' "$2"
  fi
}

# A step's command in incremental mode (--failed, --incremental): the pytest steps and the vitest suites run their
# failed tests first, then only the tests a change since their last green run reaches, untraced; the combine judges only
# shards of this tree. Any other step keeps its command (a skippable one may be skipped, by validate.sh's run_step).
incr_command() {  # step name, command
  local suite
  case "$1" in
    pytest) printf '%s' 'cd "$ROOT" && bash scripts/pytest-suite.sh incremental all' ;;
    "pytest: shard 1/2") printf '%s' 'cd "$ROOT" && bash scripts/pytest-suite.sh incremental shard 1' ;;
    "pytest: shard 2/2") printf '%s' 'cd "$ROOT" && bash scripts/pytest-suite.sh incremental shard 2' ;;
    "pytest: coverage (shards combined)") printf '%s' 'cd "$ROOT" && bash scripts/pytest-suite.sh combine-current' ;;
    *) if suite="$(incr_vitest_suite "$1")"; then printf 'cd "$ROOT" && bash scripts/lib/vitest-incremental.sh %s' "$suite"; else printf '%s' "$2"; fi ;;
  esac
}

# ---- Helpers for the steps' own scripts (environment from validate.sh's run_step) ----
INCR_MJS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/incremental.mjs"

# One line for the step's progress line and the run's summary (validate.sh prints it after `ok`).
incr_note() { [[ -z "${VALIDATE_STEP_NOTE:-}" ]] || printf '%s\n' "$*" > "$VALIDATE_STEP_NOTE"; printf '%s\n' "$*"; }

# The step's defined command, run as validate.sh would have (the fallback when nothing can be selected).
incr_run_full() {
  printf 'incremental: %s: running the full step\n' "$1"
  bash -euo pipefail -c "${VALIDATE_STEP_FULL_CMD:?run through scripts/validate.sh}"
}

# The paths changed since the step's last green run, one per line, into file $1; exit 1 (and say why) when there is no
# green run or no tree now to compare.
incr_changed_since_green() {  # out file
  local green
  [[ -n "${VALIDATE_STEP_MANIFEST:-}" && -s "$VALIDATE_STEP_MANIFEST" ]] || { echo "incremental: no tree now (not a git work tree)"; return 1; }
  green="$(node "$INCR_MJS" green-tree "${VALIDATE_STATE_DIR:?}" "${VALIDATE_STEP:?}")" || { echo "incremental: no green run of this step recorded yet"; return 1; }
  node "$INCR_MJS" changed "$green" "$VALIDATE_STEP_MANIFEST" > "$1"
  INCR_GREEN_RUN="$(node "$INCR_MJS" green "$VALIDATE_STATE_DIR" "$VALIDATE_STEP" | node -e 'console.log(JSON.parse(require("fs").readFileSync(0, "utf8")).run)')"
  INCR_GREEN_RUN="$(basename "$INCR_GREEN_RUN")"
}

# After a local full run of a vitest suite passed: how many tests it counted (vitest's JSON report), the M of a later
# incremental run's "N of M tests".
incr_record_counts() {  # step name
  local suite n
  suite="$(incr_vitest_suite "$1")" || return 0
  [[ -f "${VALIDATE_RUN:-}/vitest-$suite.json" ]] || return 0
  n="$(node "$INCR_MJS" vitest-count "$VALIDATE_RUN/vitest-$suite.json" 2>/dev/null || true)"
  incr_set_total "vitest-$suite" "$n"
}

# The number of tests the last full run of a suite counted (state counts/<name>), or empty.
incr_total() { cat "${VALIDATE_STATE_DIR:-/nonexistent}/counts/$1" 2>/dev/null || true; }
incr_set_total() { [[ -n "${VALIDATE_STATE_DIR:-}" && -n "$2" ]] || return 0; mkdir -p "$VALIDATE_STATE_DIR/counts"; printf '%s\n' "$2" > "$VALIDATE_STATE_DIR/counts/$1"; }
incr_of_total() { local total; total="$(incr_total "$1")"; printf '%s' "${total:+ of $total}"; }
