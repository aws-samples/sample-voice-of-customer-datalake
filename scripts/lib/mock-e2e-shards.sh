# shellcheck shell=bash
# The sharded dev-mock e2e run (MOCK_E2E_SHARDS > 1), sourced by scripts/mock-e2e.sh: `run_shards <n> <out> <plan>`
# runs scripts/mock-e2e.sh <n> times side by side, shard i with MOCK_E2E_SHARD=i/<n> and MOCK_E2E_OUT=<out>/shard-<i>
# (each starts and stops its own mock and Vite), its console in <out>/shard-<i>.log. Then it prints each shard's
# console, in shard order, and returns the first failing shard's code (0 when every shard passed). A TERM or an INT
# goes on to every shard, whose own traps stop what it started, and is the run's code (143, 130) once they are gone.
# With <plan> 1 it prints each shard's plan instead and starts nothing.
# bash 3.2 compatible, like mock-e2e.sh.

SHARD_PIDS=()

stop_shards() {  # signal code -> TERM every shard still running, wait for them, exit with the code
  local pid
  trap - TERM INT
  for pid in "${SHARD_PIDS[@]+"${SHARD_PIDS[@]}"}"; do kill -TERM "$pid" 2>/dev/null || true; done
  for pid in "${SHARD_PIDS[@]+"${SHARD_PIDS[@]}"}"; do wait "$pid" 2>/dev/null || true; done
  exit "$1"
}

run_shards() {
  local n="$1" out="$2" plan="$3" i rc=0 code
  local script="$ROOT/scripts/mock-e2e.sh"
  if [[ "$plan" -eq 1 ]]; then
    printf 'mock-e2e plan: %s shards side by side, each its own mock, Vite and Playwright --shard=<i>/%s\n' "$n" "$n"
    for (( i = 1; i <= n; i++ )); do
      printf '== shard %s/%s\n' "$i" "$n"
      MOCK_E2E_SHARD="$i/$n" MOCK_E2E_OUT="$out/shard-$i" bash "$script" --plan || return $?
    done
    return 0
  fi
  mkdir -p "$out"
  trap 'stop_shards 143' TERM
  trap 'stop_shards 130' INT
  for (( i = 1; i <= n; i++ )); do
    MOCK_E2E_SHARD="$i/$n" MOCK_E2E_OUT="$out/shard-$i" bash "$script" > "$out/shard-$i.log" 2>&1 &
    SHARD_PIDS+=("$!")
  done
  for (( i = 1; i <= n; i++ )); do
    code=0
    wait "${SHARD_PIDS[$(( i - 1 ))]}" || code=$?
    printf '== shard %s/%s: exit %s (output in %s)\n' "$i" "$n" "$code" "$out/shard-$i"
    cat "$out/shard-$i.log"
    [[ "$code" -eq 0 || "$rc" -ne 0 ]] || rc="$code"
  done
  trap - TERM INT
  return "$rc"
}
