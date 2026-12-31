#!/usr/bin/env bash
# A vitest suite in an incremental local run (8.00.00; validate.sh --failed / --incremental, scripts/lib/incremental.sh):
#
#   bash scripts/lib/vitest-incremental.sh cdk|stream|frontend
#
# 1. The test files that failed in the last run (vitest's own JSON report in its log folder) run first; a failure stops
#    the step there. 2. Then `vitest related` on the files changed since the suite's last green run: the tests whose
#    import graph holds a changed source file, and the test files that name a changed non-code file (they read it).
#    A changed setting the whole suite reads (its config, package.json, the lockfile, a setup file) runs the full step.
# Never with coverage: the per-file gate is not judged and .cache/coverage/<suite> is left as the full run wrote it.
# Env (from validate.sh's run_step): ROOT, CDK, FRONTEND, STREAM, VALIDATE_RUN, VALIDATE_STATE_DIR, VALIDATE_STEP,
# VALIDATE_STEP_MANIFEST, VALIDATE_STEP_FULL_CMD, VALIDATE_LAST_RUN, VALIDATE_MODE, VALIDATE_STEP_LAST_STATUS.
set -euo pipefail
: "${ROOT:?run through scripts/validate.sh}" "${CDK:?}" "${FRONTEND:?}" "${STREAM:?}" "${VALIDATE_RUN:?}"
# shellcheck source=incremental.sh
. "$(dirname "${BASH_SOURCE[0]}")/incremental.sh"
SUITE="${1:-}"
case "$SUITE" in
  cdk) DIR="$CDK"; GLOBALS="voc-datalake/package.json voc-datalake/package-lock.json voc-datalake/vitest.config.ts voc-datalake/tsconfig.json voc-datalake/lib/test-support/cdk-tmpdir.setup.ts voc-datalake/lib/test-support/synth-cache.global-setup.ts" ;;
  stream) DIR="$STREAM"; GLOBALS="voc-datalake/lambda/stream/package.json voc-datalake/lambda/stream/package-lock.json voc-datalake/lambda/stream/vitest.config.ts voc-datalake/lambda/stream/tsconfig.json" ;;
  frontend) DIR="$FRONTEND"; GLOBALS="voc-datalake/frontend/package.json voc-datalake/frontend/package-lock.json voc-datalake/frontend/vitest.config.ts voc-datalake/frontend/vite.config.ts voc-datalake/frontend/tsconfig.json voc-datalake/frontend/tsconfig.test.json voc-datalake/frontend/src/test/setup.ts" ;;
  *) echo "usage: $0 cdk|stream|frontend" >&2; exit 2 ;;
esac
GLOBALS="$GLOBALS package.json package-lock.json scripts/lib/vitest-incremental.sh"

# The suite's own flags as its full step runs it (validate.sh), without coverage, and vitest's JSON report.
vitest_in() {  # report name, vitest subcommand and its arguments...
  local report="$VALIDATE_RUN/vitest-$1.json"
  shift
  (cd "$DIR" && case "$SUITE" in
    cdk) npx vitest "$@" --testTimeout "$VALIDATE_VITEST_TIMEOUT_MS" --hookTimeout "$VALIDATE_VITEST_TIMEOUT_MS" \
           ${VALIDATE_CDK_VITEST_WORKERS:+--maxWorkers "$VALIDATE_CDK_VITEST_WORKERS"} \
           --reporter=default --reporter=json --outputFile.json="$report" ;;
    stream) npx vitest "$@" ${VALIDATE_POOL:+--testTimeout "$VALIDATE_VITEST_TIMEOUT_MS" --hookTimeout "$VALIDATE_VITEST_TIMEOUT_MS"} \
           --reporter=default --reporter=json --outputFile.json="$report" ;;
    frontend) npx vitest "$@" --testTimeout "$VALIDATE_VITEST_TIMEOUT_MS" --reporter=default --reporter=json --outputFile.json="$report" ;;
  esac)
}
count_of() { node "$INCR_MJS" vitest-count "$VALIDATE_RUN/vitest-$1.json" 2>/dev/null || echo '?'; }
TOTAL="$(incr_of_total "vitest-$SUITE")"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/vitest-incr.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

# 1. The last run's failed test files first.
FIRST=0
if [[ -n "${VALIDATE_LAST_RUN:-}" ]]; then
  : > "$WORK/failed.txt"
  for report in "$VALIDATE_LAST_RUN/vitest-$SUITE.json" "$VALIDATE_LAST_RUN/vitest-$SUITE-failed.json"; do
    if [[ -f "$report" ]]; then node "$INCR_MJS" vitest-failed "$report" >> "$WORK/failed.txt"; fi
  done
  FILES=()
  while IFS= read -r f; do if [[ -f "$f" ]]; then FILES+=("$f"); fi; done < <(sort -u "$WORK/failed.txt")
  FIRST="${#FILES[@]}"
  if [[ "$FIRST" -gt 0 ]]; then
    echo "incremental: the $FIRST test file(s) that failed in $(basename "$VALIDATE_LAST_RUN") first"
    rc=0; vitest_in "$SUITE-failed" run "${FILES[@]}" || rc=$?
    if [[ "$rc" -ne 0 ]]; then
      incr_note "failed first: $FIRST test file(s) of the last run still fail (exit $rc); no other test ran"
      exit "$rc"
    fi
  fi
fi
if [[ "${VALIDATE_MODE:-}" == failed && "${VALIDATE_STEP_LAST_STATUS:-}" == FAIL && "$FIRST" -eq 0 ]]; then
  echo "incremental: the last run's failure was no failed test file (the coverage gate, an unhandled error)"
  incr_run_full "$VALIDATE_STEP"; exit
fi

# 2. The tests a change since the last green run reaches.
incr_changed_since_green "$WORK/changed.txt" || { incr_run_full "$VALIDATE_STEP"; exit; }
for g in $GLOBALS; do
  if grep -qxF "$g" "$WORK/changed.txt"; then echo "incremental: $g changed, which the whole suite reads"; incr_run_full "$VALIDATE_STEP"; exit; fi
done
RELATED=()
while IFS= read -r path; do
  if [[ "$path" =~ \.(c|m)?(j|t)sx?$ && -f "$ROOT/$path" ]]; then RELATED+=("$ROOT/$path"); fi
done < "$WORK/changed.txt"
while IFS= read -r f; do RELATED+=("$f"); done < <(node "$INCR_MJS" mentions "$CDK" "$WORK/changed.txt" "$ROOT")
CHANGED="$(wc -l < "$WORK/changed.txt" | tr -d ' ')"
if [[ "${#RELATED[@]}" -eq 0 ]]; then
  incr_note "incremental — 0${TOTAL} tests ($CHANGED file(s) changed since ${INCR_GREEN_RUN:-the last green run}, no code or file a test reads), coverage gate not judged"
  exit 0
fi
echo "incremental: vitest related on ${#RELATED[@]} file(s) changed since ${INCR_GREEN_RUN:-the last green run}"
rc=0; vitest_in "$SUITE" related "${RELATED[@]}" --run --passWithNoTests || rc=$?   # the files first (checked on 5.1.2)
N="$(count_of "$SUITE")"
if [[ "$rc" -ne 0 ]]; then incr_note "incremental — $N${TOTAL} tests run, failed (exit $rc)"; exit "$rc"; fi
incr_note "incremental — $N${TOTAL} tests, coverage gate not judged"
