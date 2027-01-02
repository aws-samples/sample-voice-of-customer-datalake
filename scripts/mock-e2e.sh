#!/usr/bin/env bash
# The dev-mock e2e run (7.185.00), a validate.sh step (lane `e2e`, group `e2e-mock`; opt-in): every spec of the e2e suite's mock
# run (voc-datalake/frontend/e2e/lib/mock-specs.ts MOCK_SPEC_NAMES) against the dev mock and Vite, started here and stopped
# here.
#
#   bash scripts/mock-e2e.sh            in 3 shards side by side (8.00.00; about 6 GB of memory), each its own mock,
#                                       Vite and Playwright --shard=<i>/3 (below, scripts/lib/mock-e2e-shards.sh): start
#                                       the mock and Vite, run the specs (two passes, below), stop them; the first
#                                       pass's Playwright exit code, else the second's
#   MOCK_E2E_SHARDS=1 bash scripts/mock-e2e.sh   the same in one run (about 2.5 GB: a smaller machine)
#   bash scripts/mock-e2e.sh --plan     print the ports, the commands and the environment; start nothing
#
# - Both servers bind 127.0.0.1 only, on a port each picks itself and names in its ready line (the mock's "Mock API
#   server running at http://localhost:<port>", from PORT=0; Vite's "Local:   http://127.0.0.1:<port>/", its default
#   5173 or the next free port), which this script reads. No port is chosen here and bound later, a gap in which
#   another process could take it (7.217.00, as 7.214.00 did for the mock tests); two runs side by side get different
#   ports. MOCK_E2E_API_PORT and MOCK_E2E_SITE_PORT name fixed ports instead (a session's fixed pair; Vite's then
#   strict), with MOCK_E2E_SHARDS=1: shards side by side would collide on them.
# - The mock starts first: Vite takes its port (VITE_API_ENDPOINT), and Playwright both.
# - Vite runs with the flags the mock serves (workspace delete, engineering): every mock spec has its pages.
# - Two passes. The first runs every mock spec's tests but those tagged @switched. The second runs only those, against a
#   second Vite (the first one stopped; the same asked port) built with VITE_PROJECTS_PER_WORKSPACE=true: a page as it
#   is after the projects' switch, which the SPA reads once, when Vite starts. The same mock serves both (a spec sets
#   its own switch, `PUT /__mock/workspaces {"enabled": true, "resolve": true}`). The second pass runs whatever the
#   first's outcome, and the step fails when either does. Its output is MOCK_E2E_OUT/switched, its log
#   playwright-switched.log.
# - Each server must name its port and answer on it within MOCK_E2E_START_SECONDS (default 90), else the step fails
#   saying which one did not.
# - Playwright runs the mock project with one worker (its config: the specs share the mock's state), so the step needs
#   no worker cap of its own. A missing Playwright browser fails with the command that installs it.
# - On every exit (the run's end, a failure, a signal) only the processes this script started are stopped, each with
#   its own process group (TERM, then KILL after MOCK_E2E_STOP_SECONDS, 10), then waited for; nothing else is
#   touched.
# - Output: the run's own folder MOCK_E2E_OUT (default .cache/mock-e2e/<time>), its servers' logs beside it.
#
# For its tests (scripts/mock-e2e.test.mjs), each command can be replaced: MOCK_E2E_MOCK_CMD, MOCK_E2E_VITE_CMD,
# MOCK_E2E_PLAYWRIGHT_CMD, MOCK_E2E_SWITCHED_VITE_CMD, MOCK_E2E_SWITCHED_PLAYWRIGHT_CMD (run with `bash -c`). A stub
# server's command reads the port it is to bind from MOCK_E2E_API_PORT / MOCK_E2E_SITE_PORT (0: its own choice) and
# prints its real server's ready line. The default
# commands read the same variables when they run: the mock's its asked port, Vite's the mock's bound port (its API
# endpoint), Playwright's both bound ports; Vite's own port is in its flags (none, or --port <given> --strictPort).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
ROOT="$PWD"
FRONTEND="$ROOT/voc-datalake/frontend"

PLAN=0
[[ "${1:-}" == "--plan" ]] && PLAN=1
START_SECONDS="${MOCK_E2E_START_SECONDS:-90}"
[[ "$START_SECONDS" =~ ^[0-9]+$ ]] || { echo "mock-e2e: MOCK_E2E_START_SECONDS must be a number" >&2; exit 2; }
STOP_SECONDS="${MOCK_E2E_STOP_SECONDS:-10}"
[[ "$STOP_SECONDS" =~ ^[0-9]+$ ]] || { echo "mock-e2e: MOCK_E2E_STOP_SECONDS must be a number" >&2; exit 2; }
OUT="${MOCK_E2E_OUT:-$ROOT/.cache/mock-e2e/$(date -u +%Y%m%d-%H%M%S)-$$}"

# The port each server is asked to bind: 0 (its own choice, which it names) unless one is given. The mock binds 0
# itself; Vite gets no --port then and takes its own default (5173) or, if that one is taken, the next free one (its
# non-strict search binds each port it tries and moves on if another process has it; --port 0 would make Vite probe a
# port, release it and bind it after).
API_ASK="${MOCK_E2E_API_PORT:-0}"
SITE_ASK="${MOCK_E2E_SITE_PORT:-0}"
[[ "$API_ASK" =~ ^[0-9]+$ && "$SITE_ASK" =~ ^[0-9]+$ ]] || { echo "mock-e2e: the ports must be numbers" >&2; exit 2; }
SITE_FLAGS=''
[[ "$SITE_ASK" == 0 ]] || SITE_FLAGS=" --port $SITE_ASK --strictPort"

# MOCK_E2E_SHARDS=N (default 3 since 8.00.00, 1 before; 1 = one run, as before): N runs side by side, shard i of N each (`npx playwright test --shard=i/N`,
# both passes), each with a mock, a Vite and a Playwright of its own on the ports they pick, its output under
# MOCK_E2E_OUT/shard-<i> and its console in shard-<i>.log there. The mock run takes one worker because its specs share
# the mock's state; a shard shares nothing with another. Playwright splits the specs by file (the mock project is not
# fully parallel), so each shard runs whole specs, in their usual order, on a mock that starts fresh. About 2 GB of
# memory a shard (measured on 10 specs, 83 tests, the same results each time: 2.5 GB one shard, 4.5 GB two, 5.9 GB
# three; wall 530 s, 402 s, 233 s), so the default takes about 6 GB; MOCK_E2E_SHARDS=1 runs in about 2.5 GB. The
# run's code: the first failing shard's, in shard order. A shard is run as this script with MOCK_E2E_SHARD=i/N; fixed
# ports would collide, so a sharded run refuses them.
SHARDS="${MOCK_E2E_SHARDS:-3}"
[[ "$SHARDS" =~ ^[1-9][0-9]?$ ]] || { echo "mock-e2e: MOCK_E2E_SHARDS must be a number from 1 to 99" >&2; exit 2; }
SHARD="${MOCK_E2E_SHARD:-}"
[[ -z "$SHARD" || "$SHARD" =~ ^[1-9][0-9]?/[1-9][0-9]?$ ]] || { echo "mock-e2e: MOCK_E2E_SHARD must be <i>/<n>" >&2; exit 2; }
if [[ "$SHARDS" -gt 1 && -z "$SHARD" ]]; then
  [[ "$API_ASK" == 0 && "$SITE_ASK" == 0 ]] || {
    echo "mock-e2e: $SHARDS shards run on ports their servers pick: unset MOCK_E2E_API_PORT and MOCK_E2E_SITE_PORT, or set MOCK_E2E_SHARDS=1 to keep them" >&2
    exit 2
  }
  # shellcheck source=lib/mock-e2e-shards.sh
  . "$ROOT/scripts/lib/mock-e2e-shards.sh"
  run_shards "$SHARDS" "$OUT" "$PLAN"
  exit $?
fi
SHARD_FLAG=''
[[ -z "$SHARD" ]] || SHARD_FLAG=" --shard=$SHARD"
export MOCK_E2E_SHARD="$SHARD"   # (a stub command reads it)

# The commands. They read the ports from MOCK_E2E_API_PORT / MOCK_E2E_SITE_PORT when they run (escaped here): the
# mock its asked port, Vite the mock's bound port, Playwright both bound ports. Vite's own port is in SITE_FLAGS.
MOCK_CMD="${MOCK_E2E_MOCK_CMD:-cd '$FRONTEND' && PORT=\$MOCK_E2E_API_PORT exec node mock-server.js}"
VITE_CMD="${MOCK_E2E_VITE_CMD:-cd '$FRONTEND' && NO_COLOR=1 VITE_ENABLE_WORKSPACE_DELETE=true VITE_ENABLE_ENGINEERING=true \
VITE_API_ENDPOINT=http://127.0.0.1:\$MOCK_E2E_API_PORT exec npx vite --host 127.0.0.1$SITE_FLAGS}"
PLAYWRIGHT_CMD="${MOCK_E2E_PLAYWRIGHT_CMD:-cd '$FRONTEND/e2e' && E2E_MOCK=1 E2E_SITE=http://127.0.0.1:\$MOCK_E2E_SITE_PORT \
E2E_API=http://127.0.0.1:\$MOCK_E2E_API_PORT E2E_OUT='$OUT' npx playwright test -c playwright.config.ts --reporter=line \
--grep-invert '@switched( |$)'$SHARD_FLAG}"
# The second pass: the tests tagged @switched (a page as it is after the projects' switch), against a second Vite built
# with VITE_PROJECTS_PER_WORKSPACE=true (the SPA reads it once, when Vite starts: runtimeConfig.ts) and the same mock.
# The first pass leaves them out; with none tagged, the second passes.
SWITCHED_VITE_CMD="${MOCK_E2E_SWITCHED_VITE_CMD:-cd '$FRONTEND' && NO_COLOR=1 VITE_ENABLE_WORKSPACE_DELETE=true \
VITE_ENABLE_ENGINEERING=true VITE_PROJECTS_PER_WORKSPACE=true VITE_API_ENDPOINT=http://127.0.0.1:\$MOCK_E2E_API_PORT \
exec npx vite --host 127.0.0.1$SITE_FLAGS}"
SWITCHED_PLAYWRIGHT_CMD="${MOCK_E2E_SWITCHED_PLAYWRIGHT_CMD:-cd '$FRONTEND/e2e' && E2E_MOCK=1 \
E2E_SITE=http://127.0.0.1:\$MOCK_E2E_SITE_PORT E2E_API=http://127.0.0.1:\$MOCK_E2E_API_PORT E2E_OUT='$OUT/switched' \
npx playwright test -c playwright.config.ts --reporter=line --grep '@switched( |$)' --pass-with-no-tests$SHARD_FLAG}"

if [[ "$PLAN" -eq 1 ]]; then
  api='127.0.0.1:0 (the mock picks a free port and names it)'
  [[ "$API_ASK" == 0 ]] || api="127.0.0.1:$API_ASK"
  site='127.0.0.1:5173 or the next free port (Vite picks it and names it)'
  [[ "$SITE_ASK" == 0 ]] || site="127.0.0.1:$SITE_ASK"
  printf 'mock-e2e plan\n  api   %s\n  site  %s\n  out   %s\n  mock  %s\n  vite  %s\n  run   %s\n  vite2 %s\n  run2  %s\n' \
    "$api" "$site" "$OUT" "$MOCK_CMD" "$VITE_CMD" "$PLAYWRIGHT_CMD" "$SWITCHED_VITE_CMD" "$SWITCHED_PLAYWRIGHT_CMD"
  exit 0
fi

mkdir -p "$OUT"
PIDS=()
stop_groups() {
  local pid waited
  for pid in "$@"; do
    kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
  done
  # (at most MOCK_E2E_STOP_SECONDS, 10, for the groups to go; then KILL: a server that ignores TERM never holds the exit)
  for pid in "$@"; do
    waited=0
    while kill -0 -- "-$pid" 2>/dev/null && (( waited < STOP_SECONDS * 10 )); do sleep 0.1; waited=$((waited + 1)); done
    kill -KILL -- "-$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  done
}
stop_started() {
  stop_groups "${PIDS[@]+"${PIDS[@]}"}"
  PIDS=()
}
trap stop_started EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Each server in a process group of its own (a new session), so stopping it stops its children (npx's vite) and nothing
# else. util-linux setsid where there is one (Linux); else (macOS has none) perl's POSIX::setsid, then an exec of the
# command. Both keep the pid `&` started (a background child is never a group leader, so setsid needs no fork): $! is
# the session leader, its group id the one stop_groups signals. A command, never a function: `&` then forks once and
# the child execs it, where a function would run in a subshell of its own pid.
if command -v setsid >/dev/null 2>&1; then
  NEW_SESSION=(setsid)
else
  NEW_SESSION=(perl -MPOSIX -e 'POSIX::setsid() >= 0 or die "mock-e2e: setsid: $!\n"; exec { $ARGV[0] } @ARGV or die "mock-e2e: exec $ARGV[0]: $!\n"' --)
fi
start() {
  local name="$1" cmd="$2"
  "${NEW_SESSION[@]}" bash -c "$cmd" >"$OUT/$name.log" 2>&1 &
  PIDS+=("$!")
}

# Sets PORT_FOUND to the port <name>'s server (<pid>) bound, from the first line of its log matching <ready> (an
# extended regex whose match ends in the port), once 127.0.0.1:<port> accepts a connection: at most START_SECONDS,
# while the server runs. Fails naming the server otherwise (one that exits fails at once). It runs in this shell, not
# in a $(...), so a TERM or an INT while a server starts stops the run at once.
port_of() {
  local name="$1" pid="$2" ready="$3" began="$SECONDS" port=''
  PORT_FOUND=''
  while :; do
    [[ -n "$port" ]] || port="$(sed 's/\x1b\[[0-9;]*m//g' "$OUT/$name.log" 2>/dev/null | grep -oE "$ready" | head -n 1 | grep -oE '[0-9]+$' || true)"
    if [[ -n "$port" ]] && node -e "require('net').connect($port,'127.0.0.1').on('connect',()=>process.exit(0)).on('error',()=>process.exit(1))"; then
      PORT_FOUND="$port"
      return 0
    fi
    if ! kill -0 "$pid" 2>/dev/null; then
      # (one more read: it may have named its port just before it exited)
      [[ -n "$port" ]] || port="$(sed 's/\x1b\[[0-9;]*m//g' "$OUT/$name.log" 2>/dev/null | grep -oE "$ready" | head -n 1 | grep -oE '[0-9]+$' || true)"
      if [[ -n "$port" ]]; then
        printf 'mock-e2e: the %s exited before it answered on 127.0.0.1:%s, the port it named (its log: %s)\n' "$name" "$port" "$OUT/$name.log" >&2
      else
        printf 'mock-e2e: the %s exited before it named the port it bound (its log: %s)\n' "$name" "$OUT/$name.log" >&2
      fi
      return 1
    fi
    if (( SECONDS - began >= START_SECONDS )); then
      if [[ -n "$port" ]]; then
        printf 'mock-e2e: the %s named 127.0.0.1:%s but did not answer on it in %s s (its log: %s)\n' "$name" "$port" \
          "$START_SECONDS" "$OUT/$name.log" >&2
      else
        printf 'mock-e2e: the %s did not name the port it bound in %s s (its log: %s)\n' "$name" "$START_SECONDS" \
          "$OUT/$name.log" >&2
      fi
      return 1
    fi
    sleep 0.2
  done
}

# (a server's command finds the port it is to bind there: 0 for its own choice, or the one given)
export MOCK_E2E_API_PORT="$API_ASK" MOCK_E2E_SITE_PORT="$SITE_ASK"
start mock "$MOCK_CMD"
port_of mock "${PIDS[0]}" 'Mock API server running at http://localhost:[0-9]+'
export MOCK_E2E_API_PORT="$PORT_FOUND"
start vite "$VITE_CMD"
port_of vite "${PIDS[1]}" 'Local: +http://127\.0\.0\.1:[0-9]+'
export MOCK_E2E_SITE_PORT="$PORT_FOUND"

# (in the background, in a group of its own, so a TERM to this script stops it at once, as it stops the servers)
"${NEW_SESSION[@]}" bash -c "set -o pipefail; { $PLAYWRIGHT_CMD
} 2>&1 | tee '$OUT/playwright.log'" &
PIDS+=("$!")
set +e
wait "$!"
status=$?
set -e

# The second pass (the @switched tests): the first Vite stopped, a second one on the port asked for (a fixed pair keeps
# its site port), built as after the projects' switch; the same mock. It runs whatever the first pass's outcome.
stop_groups "${PIDS[1]}" "${PIDS[2]}"
PIDS=("${PIDS[0]}")  # (only the mock is still running: the exit trap never signals a stopped group's id again)
export MOCK_E2E_SITE_PORT="$SITE_ASK"
start vite-switched "$SWITCHED_VITE_CMD"
if ! port_of vite-switched "${PIDS[1]}" 'Local: +http://127\.0\.0\.1:[0-9]+'; then
  # (the first pass's own failure, when it failed, is the step's code; else the switched Vite's)
  [[ "$status" -ne 0 ]] && exit "$status"
  exit 1
fi
export MOCK_E2E_SITE_PORT="$PORT_FOUND"
"${NEW_SESSION[@]}" bash -c "set -o pipefail; { $SWITCHED_PLAYWRIGHT_CMD
} 2>&1 | tee '$OUT/playwright-switched.log'" &
PIDS+=("$!")
set +e
wait "$!"
switched=$?
set -e

for log in playwright playwright-switched; do
  if grep -q "Executable doesn't exist\|npx playwright install" "$OUT/$log.log" 2>/dev/null; then
    printf 'mock-e2e: a Playwright browser is missing: run `cd voc-datalake/frontend/e2e && npx playwright install chromium`\n' >&2
    break
  fi
done
# (the step fails when either pass does: the first pass's code, else the second's)
[[ "$status" -ne 0 ]] && exit "$status"
exit "$switched"
