#!/usr/bin/env bash
# The dev-mock e2e run (7.185.00), a validate.sh step (lane `e2e`, group `e2e-mock`; opt-in): every spec of the e2e suite's mock
# run (voc-datalake/frontend/e2e/lib/env.ts MOCK_SPEC_NAMES) against the dev mock and Vite, started here and stopped
# here.
#
#   bash scripts/mock-e2e.sh            start the mock and Vite, run the specs, stop both; Playwright's exit code
#   bash scripts/mock-e2e.sh --plan     print the ports, the commands and the environment; start nothing
#
# - Both servers bind 127.0.0.1 only, on ports the OS hands out (a socket bound to port 0, its port read back and
#   released, so two runs side by side are handed different ports; a port taken in the moment before a server binds
#   it makes that server exit, and the step fails at once, naming it).
# - Vite runs with the flags the mock serves (workspace delete, engineering): every mock spec has its pages.
# - Each server must answer within MOCK_E2E_START_SECONDS (default 90), else the step fails saying which one did not.
# - Playwright runs the mock project with one worker (its config: the specs share the mock's state), so the step needs
#   no worker cap of its own. A missing Playwright browser fails with the command that installs it.
# - On every exit (the run's end, a failure, a signal) only the processes this script started are stopped, each with
#   its own process group (TERM, then KILL after MOCK_E2E_STOP_SECONDS, 10), then waited for; nothing else is
#   touched.
# - Output: the run's own folder MOCK_E2E_OUT (default .cache/mock-e2e/<time>), its servers' logs beside it.
#
# For its tests (scripts/mock-e2e.test.mjs), each command can be replaced: MOCK_E2E_MOCK_CMD, MOCK_E2E_VITE_CMD,
# MOCK_E2E_PLAYWRIGHT_CMD (run with `bash -c`, the ports in MOCK_E2E_API_PORT / MOCK_E2E_SITE_PORT).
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

# A free port on 127.0.0.1, as the OS hands it out (bound to port 0, read back, released).
free_port() {
  node -e "const s=require('net').createServer();s.listen(0,'127.0.0.1',()=>{process.stdout.write(String(s.address().port));s.close()})"
}

API_PORT="${MOCK_E2E_API_PORT:-$(free_port)}"
SITE_PORT="${MOCK_E2E_SITE_PORT:-$(free_port)}"
[[ "$API_PORT" != "$SITE_PORT" ]] || SITE_PORT="$(free_port)"
export MOCK_E2E_API_PORT="$API_PORT" MOCK_E2E_SITE_PORT="$SITE_PORT"

MOCK_CMD="${MOCK_E2E_MOCK_CMD:-cd '$FRONTEND' && PORT=$API_PORT exec node mock-server.js}"
VITE_CMD="${MOCK_E2E_VITE_CMD:-cd '$FRONTEND' && VITE_ENABLE_WORKSPACE_DELETE=true VITE_ENABLE_ENGINEERING=true \
VITE_API_ENDPOINT=http://127.0.0.1:$API_PORT exec npx vite --host 127.0.0.1 --port $SITE_PORT --strictPort}"
PLAYWRIGHT_CMD="${MOCK_E2E_PLAYWRIGHT_CMD:-cd '$FRONTEND/e2e' && E2E_MOCK=1 E2E_SITE=http://127.0.0.1:$SITE_PORT \
E2E_API=http://127.0.0.1:$API_PORT E2E_OUT='$OUT' npx playwright test -c playwright.config.ts --reporter=line}"

if [[ "$PLAN" -eq 1 ]]; then
  printf 'mock-e2e plan\n  api   127.0.0.1:%s\n  site  127.0.0.1:%s\n  out   %s\n  mock  %s\n  vite  %s\n  run   %s\n' \
    "$API_PORT" "$SITE_PORT" "$OUT" "$MOCK_CMD" "$VITE_CMD" "$PLAYWRIGHT_CMD"
  exit 0
fi

mkdir -p "$OUT"
PIDS=()
stop_started() {
  local pid waited
  for pid in "${PIDS[@]+"${PIDS[@]}"}"; do
    kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
  done
  # (at most MOCK_E2E_STOP_SECONDS, 10, for the groups to go; then KILL: a server that ignores TERM never holds the exit)
  for pid in "${PIDS[@]+"${PIDS[@]}"}"; do
    waited=0
    while kill -0 -- "-$pid" 2>/dev/null && (( waited < STOP_SECONDS * 10 )); do sleep 0.1; waited=$((waited + 1)); done
    kill -KILL -- "-$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  done
  PIDS=()
}
trap stop_started EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Each server in a process group of its own (setsid), so stopping it stops its children (npx's vite) and nothing else.
start() {
  local name="$1" cmd="$2"
  setsid bash -c "$cmd" >"$OUT/$name.log" 2>&1 &
  PIDS+=("$!")
}

# Waits until 127.0.0.1:<port> accepts a connection, at most START_SECONDS, while its server (<pid>) runs; fails naming
# the server otherwise (one that exits, a port taken meanwhile among them, fails at once).
answers() {
  local name="$1" port="$2" pid="$3" waited=0
  until node -e "require('net').connect($port,'127.0.0.1').on('connect',()=>process.exit(0)).on('error',()=>process.exit(1))"; do
    if ! kill -0 "$pid" 2>/dev/null; then
      printf 'mock-e2e: the %s exited before it answered on 127.0.0.1:%s (its log: %s)\n' "$name" "$port" "$OUT/$name.log" >&2
      return 1
    fi
    if (( waited >= START_SECONDS )); then
      printf 'mock-e2e: the %s did not answer on 127.0.0.1:%s in %s s (its log: %s)\n' "$name" "$port" "$START_SECONDS" \
        "$OUT/$name.log" >&2
      return 1
    fi
    sleep 1
    waited=$((waited + 1))
  done
}

start mock "$MOCK_CMD"
start vite "$VITE_CMD"
answers mock "$API_PORT" "${PIDS[0]}"
answers vite "$SITE_PORT" "${PIDS[1]}"

# (in the background, in a group of its own, so a TERM to this script stops it at once, as it stops the servers)
setsid bash -c "set -o pipefail; { $PLAYWRIGHT_CMD
} 2>&1 | tee '$OUT/playwright.log'" &
PIDS+=("$!")
set +e
wait "$!"
status=$?
set -e
if [[ "$status" -ne 0 ]] && grep -q "Executable doesn't exist\|npx playwright install" "$OUT/playwright.log"; then
  printf 'mock-e2e: a Playwright browser is missing: run `cd voc-datalake/frontend/e2e && npx playwright install chromium`\n' >&2
fi
exit "$status"
