#!/usr/bin/env bash
# The Python suite's pytest runs for scripts/validate.sh (docs/coverage-gate.md): in one go, or in two shards and a
# combine of their coverage (8.00.00: CI runs the shards in two jobs at once, each about half of the one py job's time).
#
#   bash scripts/pytest-suite.sh all        the full gate's "pytest" step (lane py): the traced, parallel run of every
#                                           test not marked `timing`, its coverage reports, the per-file coverage gate,
#                                           then every `timing` test in one process, untraced
#   bash scripts/pytest-suite.sh shard 1|2  "pytest: shard <k>/2" (lanes py1, py2; CI's validate (py1), validate (py2)):
#                                           the traced run of shard k's test modules (lambda/shared/test/pytest_shard.py:
#                                           shard 1 = lambda/api/ and lambda/jobs/ but two jobs' folders, shard 2 =
#                                           every other), its coverage data kept as
#                                           .cache/coverage/shards/python-<k>.coverage only once the run passed, no
#                                           report and no gate; shard 2 then runs every `timing` test, as `all`
#   bash scripts/pytest-suite.sh combine    "pytest: coverage (shards combined)" (lane pycov; CI's validate (pycov)): both
#                                           shards' data combined into the data file `all` writes, the same three reports
#                                           (terminal, html, .cache/coverage/python.json), then the same per-file gate.
#                                           A shard's data missing fails it: it never judges one shard's coverage alone.
#                                           Nor of another tree: each shard stamps its data with the tree it tested
#                                           (tree_stamp below), and the combine refuses, naming it, a shard whose stamp
#                                           is not the tree's now (a shard 1 re-run after a fix beside a shard 2 of before).
#
# Every pytest run starts in voc-datalake/ with the lambda folder on PYTHONPATH and the network guard loaded
# (lambda/shared/test/network_guard.py). `timing` tests bound their own running time, so they run apart from the parallel,
# traced run, where neither the tracer nor the other workers decide their result. (A shard's log still holds the term
# report pytest.ini's addopts asks for, of that shard's data alone: the gate is the combine's.)
# Env (exported by validate.sh): ROOT, CDK, PYTHON_BIN, VALIDATE_PYTEST_WORKERS, COVERAGE_PRUNE (empty on CI), VALIDATE_RUN
# (the run's log folder); GITHUB_SHA on CI.
set -euo pipefail
: "${ROOT:?run through scripts/validate.sh}" "${CDK:?}" "${PYTHON_BIN:?}" "${VALIDATE_PYTEST_WORKERS:?}"
COVERAGE_PRUNE="${COVERAGE_PRUNE:-}"
SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"   # this script's folder (a test runs it on another ROOT)
SELECT="$SCRIPTS/lib/pytest_select.py"
# shellcheck source=lib/incremental.sh
. "$SCRIPTS/lib/incremental.sh"
COV="$ROOT/.cache/coverage"
SHARDS="$COV/shards"
RCFILE="$ROOT/scripts/coverage/python.coveragerc"

run_pytest() {
  (cd "$CDK" && PYTHONPATH="$CDK/lambda${PYTHONPATH:+:$PYTHONPATH}" PYTEST_PLUGINS=shared.test.network_guard \
    "$PYTHON_BIN" -m pytest -q --no-header --tb=short -p no:cacheprovider "$@")
}
# Every parallel run (the traced one and, 8.00.00, the incremental ones) goes through this one command: workers, then
# pytest's arguments (lambda/shared/test/test_network_guard.py holds the suite to one parallel and one serial pytest).
parallel() { local workers="$1"; shift; run_pytest -n "$workers" --dist loadgroup "$@"; }
traced() { parallel "$VALIDATE_PYTEST_WORKERS" -m "not timing" --cov-config="$RCFILE" "$@"; }
timing() { run_pytest -p no:xdist --no-cov -m timing "$@"; }
# (8.00.00) A local run's junit report in the run's log folder: the failed tests a later `validate.sh --failed` runs
# first (scripts/lib/incremental.sh). Empty on CI and outside validate.sh: no report, the command as before.
junit() { if [[ -n "${VALIDATE_RUN:-}" && -z "${GITHUB_ACTIONS:-}" ]]; then printf -- '--junitxml=%s/pytest-%s.xml' "$VALIDATE_RUN" "$1"; fi; }
# The tests a local full run counted (the M of an incremental run's "N of M tests").
count_tests() {  # label, junit labels...
  local label="$1" files=() l
  [[ -n "${VALIDATE_RUN:-}" && -z "${GITHUB_ACTIONS:-}" && -n "${VALIDATE_STATE_DIR:-}" ]] || return 0
  shift
  for l in "$@"; do files+=("$VALIDATE_RUN/pytest-$l.xml"); done
  incr_set_total "pytest-$label" "$("$PYTHON_BIN" "$SELECT" count "${files[@]}" 2>/dev/null || true)"
}
coverage_gate() { (cd "$ROOT" && node scripts/coverage/check-per-file-coverage.mjs ${COVERAGE_PRUNE:+"$COVERAGE_PRUNE"} --suite python); }
fresh_report() { mkdir -p "$COV" && rm -f "$COV"/python.coverage* "$COV/python.json"; }
shard_data() { printf '%s/python-%s.coverage' "$SHARDS" "$1"; }
shard_stamp() { printf '%s/python-%s.stamp' "$SHARDS" "$1"; }
# What a shard tested (8.00.00), stamped beside its data: on CI the run's commit (GITHUB_SHA: the same in every job of a
# run, a re-run of its failed jobs included); elsewhere HEAD with a digest of the uncommitted changes to tracked files
# and of the untracked files under voc-datalake/ (names and contents; ignored files left out, so the runs' own caches
# and reports never move it); outside a git work tree, this validate run, so there only a combine in the same run as
# both shards passes.
tree_stamp() {
  if [[ -n "${GITHUB_SHA:-}" ]]; then printf 'commit %s\n' "$GITHUB_SHA"; return; fi
  if ! git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    printf 'validate run %s\n' "${VALIDATE_RUN:?outside a git work tree, run through scripts/validate.sh}"; return
  fi
  local digest
  digest="$( {
    git -C "$ROOT" diff HEAD --binary --no-ext-diff --no-textconv
    git -C "$ROOT" ls-files -z --others --exclude-standard -- voc-datalake | while IFS= read -r -d '' f; do
      printf '%s\0%s\n' "$f" "$(git -C "$ROOT" hash-object -- "$f")"
    done
  } | git hash-object --stdin)"
  printf 'HEAD %s, working tree %s\n' "$(git -C "$ROOT" rev-parse HEAD)" "$digest"
}

# Both shards' data present and stamped with the tree now; otherwise says which is not (stderr) and returns 1.
shards_current() {
  local now k stamp
  now="$(tree_stamp)"
  for k in 1 2; do
    [[ -s "$(shard_data "$k")" ]] || {
      printf 'pytest-suite: no coverage data of shard %s/2 (%s): its run did not pass, or (CI) validate (py%s) uploaded none\n' \
        "$k" "$(shard_data "$k")" "$k" >&2
      return 1
    }
    stamp="$(cat "$(shard_stamp "$k")" 2>/dev/null || true)"
    [[ "$stamp" == "$now" ]] || {
      printf 'pytest-suite: the coverage data of shard %s/2 is of another tree (%s; now %s): run the shard again (validate.sh --lane py%s,pycov or --failed)\n' \
        "$k" "${stamp:-no stamp}" "$now" "$k" >&2
      return 1
    }
  done
}
combine_shards() {
  fresh_report
  # From voc-datalake/, as the traced run: the data's paths are relative to it (relative_files), and so is data_file.
  (cd "$CDK" && "$PYTHON_BIN" -m coverage combine --keep --rcfile="$RCFILE" "$(shard_data 1)" "$(shard_data 2)" \
    && "$PYTHON_BIN" -m coverage report --rcfile="$RCFILE" -i --show-missing --skip-covered \
    && "$PYTHON_BIN" -m coverage html --rcfile="$RCFILE" -i -q -d "$COV/python-html" \
    && "$PYTHON_BIN" -m coverage json --rcfile="$RCFILE" -i -q -o "$COV/python.json")
  coverage_gate
}

# ---- Incremental (8.00.00; validate.sh --failed / --incremental, scripts/lib/incremental.sh) ----
# Never traced (--no-cov): no coverage data is written, so the full run's .cache/coverage stays as it was, and the
# per-file gate is not judged. pytest's "no tests collected" (5) is a pass: a selection may hold no test of a kind.
pass_empty() { local rc=0; "$@" || rc=$?; [[ "$rc" -eq 5 ]] && rc=0; return "$rc"; }
lines() { [[ -s "$1" ]] && wc -l < "$1" | tr -d ' ' || echo 0; }
# The run's arguments from a list file: the node ids or modules, or, past 500 ids, their modules (the command line's
# length), into the array ARGS.
args_of() {
  ARGS=()
  local line
  if [[ "$(lines "$1")" -gt 500 ]]; then
    while IFS= read -r line; do ARGS+=("$line"); done < <(sed 's/::.*//' "$1" | awk '!seen[$0]++')
  else
    while IFS= read -r line; do ARGS+=("$line"); done < "$1"
  fi
}

# The last run's failed tests of this step, first (-n 2, untraced). Sets FIRST_COUNT; returns pytest's exit code.
failed_first() {  # label, shard ('' | k), work folder
  local label="$1" shard="$2" work="$3" report rc=0 j
  FIRST_COUNT=0
  [[ -n "${VALIDATE_LAST_RUN:-}" ]] || return 0
  : > "$work/failed.txt"; : > "$work/failed-timing.txt"
  for report in "$VALIDATE_LAST_RUN"/pytest-*.xml; do
    [[ -f "$report" ]] || continue
    if [[ "$report" == *-timing.xml ]]; then
      [[ "$shard" == 1 ]] && continue   # shard 2 runs every timing test
      "$PYTHON_BIN" "$SELECT" failed --cdk "$CDK" "$report" >> "$work/failed-timing.txt"
    else
      "$PYTHON_BIN" "$SELECT" failed --cdk "$CDK" ${shard:+--shard "$shard"} "$report" >> "$work/failed.txt"
    fi
  done
  FIRST_COUNT=$(( $(lines "$work/failed.txt") + $(lines "$work/failed-timing.txt") ))
  [[ "$FIRST_COUNT" -gt 0 ]] || return 0
  echo "incremental: the $FIRST_COUNT test(s) that failed in $(basename "$VALIDATE_LAST_RUN") first"
  if [[ -s "$work/failed.txt" ]]; then
    args_of "$work/failed.txt"; j="$(junit "$label-failed")"
    pass_empty parallel 2 --no-cov ${j:+"$j"} "${ARGS[@]}" || rc=$?
  fi
  if [[ "$rc" -eq 0 && -s "$work/failed-timing.txt" ]]; then
    args_of "$work/failed-timing.txt"; j="$(junit "$label-failed-timing")"
    pass_empty timing ${j:+"$j"} "${ARGS[@]}" || rc=$?
  fi
  if [[ "$rc" -eq 4 ]]; then   # pytest's usage error: a failed test of then is gone (renamed, deleted)
    echo "incremental: a test that failed then no longer exists; going on with the tests a change reaches"
    rc=0
  fi
  return "$rc"
}

incremental_run() {  # label (all | shard-k), shard ('' | k)
  local label="$1" shard="$2" work rc=0 j jt changed n total
  work="$(mktemp -d "${TMPDIR:-/tmp}/pytest-incr.XXXXXX")"
  VALIDATE_RUN="${VALIDATE_RUN:-$work}"
  failed_first "$label" "$shard" "$work" || rc=$?
  if [[ "$rc" -ne 0 ]]; then
    incr_note "failed first: the last run's failed tests still fail (exit $rc); no other test ran"
    rm -rf "$work"; return "$rc"
  fi
  if [[ "${VALIDATE_MODE:-}" == failed && "${VALIDATE_STEP_LAST_STATUS:-}" == FAIL && "$FIRST_COUNT" -eq 0 ]]; then
    echo "incremental: the last run's failure was no failed test (the coverage gate, a collection or setup failure)"
    rm -rf "$work"; incr_run_full "${VALIDATE_STEP:-pytest}"; return
  fi
  if ! incr_changed_since_green "$work/changed.txt"; then rm -rf "$work"; incr_run_full "${VALIDATE_STEP:-pytest}"; return; fi
  changed="$(lines "$work/changed.txt")"
  "$PYTHON_BIN" "$SELECT" affected --cdk "$CDK" --changed "$work/changed.txt" ${shard:+--with-shard} \
    --cache "${VALIDATE_STATE_DIR:-$work}/pytest-facts.json" > "$work/affected.txt"
  if [[ "$(head -n 1 "$work/affected.txt")" == ALL* ]]; then
    echo "incremental: $(head -n 1 "$work/affected.txt" | cut -c5-) changed, which every test reads"
    rm -rf "$work"; incr_run_full "${VALIDATE_STEP:-pytest}"; return
  fi
  if [[ -n "$shard" ]]; then
    awk -F'\t' -v k="$shard" '$1 == k { print $2 }' "$work/affected.txt" > "$work/traced.txt"
    if [[ "$shard" == 2 ]]; then cut -f2 "$work/affected.txt" > "$work/timing.txt"; else : > "$work/timing.txt"; fi
  else
    cp "$work/affected.txt" "$work/traced.txt"; cp "$work/affected.txt" "$work/timing.txt"
  fi
  total="$(incr_of_total "pytest-$label")"
  if [[ ! -s "$work/traced.txt" && ! -s "$work/timing.txt" ]]; then
    incr_note "incremental — 0${total} tests ($changed file(s) changed since ${INCR_GREEN_RUN:-the last green run}, none reaches a test), coverage gate not judged"
    rm -rf "$work"; return 0
  fi
  echo "incremental: $(lines "$work/traced.txt") test module(s) reached by $changed file(s) changed since ${INCR_GREEN_RUN:-the last green run}:"
  sed 's/^/  /' "$work/traced.txt"
  j="$(junit "$label")"; jt="$(junit "$label-timing")"
  if [[ -s "$work/traced.txt" ]]; then
    n="$(lines "$work/traced.txt")"; [[ "$n" -gt "$VALIDATE_PYTEST_WORKERS" ]] && n="$VALIDATE_PYTEST_WORKERS"
    args_of "$work/traced.txt"
    pass_empty parallel "$n" -m "not timing" --no-cov ${j:+"$j"} "${ARGS[@]}" || rc=$?
  fi
  if [[ "$rc" -eq 0 && -s "$work/timing.txt" ]]; then
    args_of "$work/timing.txt"
    pass_empty timing ${jt:+"$jt"} "${ARGS[@]}" || rc=$?
  fi
  n="$("$PYTHON_BIN" "$SELECT" count "$VALIDATE_RUN/pytest-$label.xml" "$VALIDATE_RUN/pytest-$label-timing.xml" 2>/dev/null || echo '?')"
  rm -rf "$work"
  if [[ "$rc" -ne 0 ]]; then incr_note "incremental — $n${total} tests run, failed (exit $rc)"; return "$rc"; fi
  incr_note "incremental — $n${total} tests, coverage gate not judged"
}

case "${1:-}" in
  all)
    fresh_report
    j="$(junit all)"; jt="$(junit all-timing)"
    traced --cov-report=term-missing:skip-covered --cov-report=html:"$COV/python-html" --cov-report=json:"$COV/python.json" ${j:+"$j"}
    coverage_gate
    timing ${jt:+"$jt"}
    count_tests all all all-timing
    ;;
  shard)
    k="${2:-}"
    [[ "$k" == 1 || "$k" == 2 ]] || { echo "usage: $0 shard 1|2" >&2; exit 2; }
    data="$(shard_data "$k")"
    mkdir -p "$SHARDS" && rm -f "$data"* "$(shard_stamp "$k")"
    stamp="$(tree_stamp)"   # before the run: what it tests
    j="$(junit "shard-$k")"; jt="$(junit "shard-$k-timing")"
    # The run writes its data under another name (its workers' files beside it), so a run that failed leaves no data a
    # combine could take for this shard's.
    (export COVERAGE_FILE="$data.run" VALIDATE_PYTEST_SHARD="$k/2"; traced -p shared.test.pytest_shard --cov-report= ${j:+"$j"})
    printf '%s\n' "$stamp" > "$(shard_stamp "$k")"
    mv "$data.run" "$data"
    if [[ "$k" == 2 ]]; then timing ${jt:+"$jt"}; count_tests shard-2 shard-2 shard-2-timing; else count_tests shard-1 shard-1; fi
    ;;
  combine)
    shards_current || exit 1
    combine_shards
    ;;
  combine-current)   # (8.00.00) the combine in an incremental run: it judges only shards of the tree now
    if why="$(shards_current 2>&1)"; then
      combine_shards
    else
      printf '%s\n' "$why"
      incr_note "not judged: the shards' coverage data is not of this tree (an incremental run writes none); the full gate judges it"
    fi
    ;;
  incremental)   # (8.00.00) the failed tests first, then the affected ones, untraced (scripts/lib/incremental.sh)
    case "${2:-}" in
      all) incremental_run all "" ;;
      shard) [[ "${3:-}" == 1 || "${3:-}" == 2 ]] || { echo "usage: $0 incremental all | shard 1|2" >&2; exit 2; }
        incremental_run "shard-$3" "$3" ;;
      *) echo "usage: $0 incremental all | shard 1|2" >&2; exit 2 ;;
    esac
    ;;
  *) echo "usage: $0 all | shard 1|2 | combine | combine-current | incremental all|shard 1|2" >&2; exit 2 ;;
esac
