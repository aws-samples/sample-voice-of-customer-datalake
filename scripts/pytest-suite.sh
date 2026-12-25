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
COV="$ROOT/.cache/coverage"
SHARDS="$COV/shards"
RCFILE="$ROOT/scripts/coverage/python.coveragerc"

run_pytest() {
  (cd "$CDK" && PYTHONPATH="$CDK/lambda${PYTHONPATH:+:$PYTHONPATH}" PYTEST_PLUGINS=shared.test.network_guard \
    "$PYTHON_BIN" -m pytest -q --no-header --tb=short -p no:cacheprovider "$@")
}
traced() { run_pytest -n "$VALIDATE_PYTEST_WORKERS" --dist loadgroup -m "not timing" --cov-config="$RCFILE" "$@"; }
timing() { run_pytest -p no:xdist --no-cov -m timing; }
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

case "${1:-}" in
  all)
    fresh_report
    traced --cov-report=term-missing:skip-covered --cov-report=html:"$COV/python-html" --cov-report=json:"$COV/python.json"
    coverage_gate
    timing
    ;;
  shard)
    k="${2:-}"
    [[ "$k" == 1 || "$k" == 2 ]] || { echo "usage: $0 shard 1|2" >&2; exit 2; }
    data="$(shard_data "$k")"
    mkdir -p "$SHARDS" && rm -f "$data"* "$(shard_stamp "$k")"
    stamp="$(tree_stamp)"   # before the run: what it tests
    # The run writes its data under another name (its workers' files beside it), so a run that failed leaves no data a
    # combine could take for this shard's.
    (export COVERAGE_FILE="$data.run" VALIDATE_PYTEST_SHARD="$k/2"; traced -p shared.test.pytest_shard --cov-report=)
    printf '%s\n' "$stamp" > "$(shard_stamp "$k")"
    mv "$data.run" "$data"
    if [[ "$k" == 2 ]]; then timing; fi
    ;;
  combine)
    now="$(tree_stamp)"
    for k in 1 2; do
      [[ -s "$(shard_data "$k")" ]] || {
        printf 'pytest-suite: no coverage data of shard %s/2 (%s): its run did not pass, or (CI) validate (py%s) uploaded none\n' \
          "$k" "$(shard_data "$k")" "$k" >&2
        exit 1
      }
      stamp="$(cat "$(shard_stamp "$k")" 2>/dev/null || true)"
      [[ "$stamp" == "$now" ]] || {
        printf 'pytest-suite: the coverage data of shard %s/2 is of another tree (%s; now %s): run the shard again (validate.sh --lane py%s,pycov or --failed)\n' \
          "$k" "${stamp:-no stamp}" "$now" "$k" >&2
        exit 1
      }
    done
    fresh_report
    # From voc-datalake/, as the traced run: the data's paths are relative to it (relative_files), and so is data_file.
    (cd "$CDK" && "$PYTHON_BIN" -m coverage combine --keep --rcfile="$RCFILE" "$(shard_data 1)" "$(shard_data 2)" \
      && "$PYTHON_BIN" -m coverage report --rcfile="$RCFILE" -i --show-missing --skip-covered \
      && "$PYTHON_BIN" -m coverage html --rcfile="$RCFILE" -i -q -d "$COV/python-html" \
      && "$PYTHON_BIN" -m coverage json --rcfile="$RCFILE" -i -q -o "$COV/python.json")
    coverage_gate
    ;;
  *) echo "usage: $0 all | shard 1|2 | combine" >&2; exit 2 ;;
esac
