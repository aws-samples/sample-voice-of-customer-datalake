#!/usr/bin/env bash
# Waits before a heavy step starts while the machine is loaded (7.105.00): until the 5-minute load average is under
# <max>, checking every 30 s, after one line saying it waits and why; after <max-wait> minutes it starts anyway, with a
# warning. The load: the second field of /proc/loadavg (Linux), or of `sysctl -n vm.loadavg` on macOS, whose answer is
# `{ 1-min 5-min 15-min }`.
#
#   bash scripts/lib/load-wait.sh <what> <max> <max-wait-minutes> [-- <command…>]
#   e.g. bash scripts/lib/load-wait.sh codeql "${VOC_CODEQL_MAX_LOAD:-}" "${VOC_CODEQL_MAX_WAIT:-60}" -- bash scripts/codeql.sh
#
# An empty <max> is 0.85 x the machine's online CPUs (`getconf _NPROCESSORS_ONLN`, else macOS's `sysctl -n hw.ncpu`):
# the load average is the whole machine's, so it is never held to the CPUs this run may use (nproc), which validate.sh's
# node-0 pin or the host's own narrowing makes a fraction of them.
# No wait: in CI (GITHUB_ACTIONS), on a machine with neither load source, or when the source holds no number.
# Every number is read and printed with a `.` decimal mark (awk under LC_ALL=C), whatever the machine's locale.
# Once it may start it execs the command after `--` (its exit code is this one's), else exits 0; 2 when an argument
# or setting is not a number.
# Test hooks, for tests only: VALIDATE_LOADAVG_FILE (the /proc/loadavg stand-in; set and empty: none),
# VALIDATE_UNAME (the system's name, as `uname -s` says it), VALIDATE_SYSCTL (the sysctl command),
# VALIDATE_LOAD_WAIT_SECONDS (the 30 s between checks), VALIDATE_MACHINE_CPUS (the machine's CPU count). validate.sh's
# own VALIDATE_CPUS (the run's count) is not read.
# bash 3.2 compatible, like validate.sh.
set -euo pipefail
NUM='^[0-9]+([.][0-9]+)?$'
what="${1:?usage: load-wait.sh <what> <max> <max-wait-minutes>}"
max="${2-}"
max_wait="${3:?usage: load-wait.sh <what> <max> <max-wait-minutes>}"
every="${VALIDATE_LOAD_WAIT_SECONDS:-30}"
refuse() { printf 'load-wait: %s: %s\n' "$what" "$1" >&2; exit 2; }
calc() { LC_ALL=C awk "$@"; }   # numbers with a `.` decimal mark, whatever the locale
HAS_CMD=0
if [[ $# -gt 3 ]]; then
  [[ "$4" == -- && $# -gt 4 ]] || refuse "after the three arguments comes -- <command…> (got ${4})"
  shift 4; HAS_CMD=1
fi
start() { if [[ "$HAS_CMD" -eq 1 ]]; then exec "$@"; fi; exit 0; }
[[ "$max_wait" =~ $NUM ]] || refuse "the longest wait must be a number of minutes (got $max_wait)"
[[ "$every" =~ $NUM ]] && calc -v s="$every" 'BEGIN { exit !(s > 0) }' || refuse "the interval must be a number of seconds over 0 (got $every)"
why=""
if [[ -z "$max" ]]; then
  # The machine's online CPUs, never this run's affinity (nproc): the load average counts the whole machine's work.
  cpus="${VALIDATE_MACHINE_CPUS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4)}"
  [[ "$cpus" =~ ^[0-9]+$ ]] || refuse "the CPU count must be a whole number (got $cpus)"
  max="$(calc -v c="$cpus" 'BEGIN { printf "%.2f", 0.85 * c }')"
  why=" (0.85 x the machine's $cpus CPUs)"
fi
[[ "$max" =~ $NUM ]] || refuse "the load limit must be a number (got $max)"
[[ -z "${GITHUB_ACTIONS:-}" ]] || start "$@"
# The load's source: the stand-in file when one is named; else /proc/loadavg; else macOS's sysctl.
file="${VALIDATE_LOADAVG_FILE-/proc/loadavg}"
use_sysctl=0
if [[ -z "$file" || ! -r "$file" ]]; then
  [[ -z "${VALIDATE_LOADAVG_FILE+set}" || -z "$file" ]] || start "$@"   # a named stand-in that is missing: no wait
  [[ "${VALIDATE_UNAME:-$(uname -s 2>/dev/null || true)}" == Darwin ]] || start "$@"
  use_sysctl=1
fi
read_load() {
  if [[ "$use_sysctl" -eq 1 ]]; then
    "${VALIDATE_SYSCTL:-sysctl}" -n vm.loadavg 2>/dev/null | calc '{ gsub(/[{}]/, ""); print $2; exit }'
  else
    calc '{ print $2; exit }' "$file" 2>/dev/null
  fi
}
waited=0   # seconds, summed from the interval (no clock read): bounded by <max-wait>
while :; do
  load="$(read_load || true)"
  [[ "$load" =~ $NUM ]] || start "$@"
  if calc -v l="$load" -v m="$max" 'BEGIN { exit !(l < m) }'; then start "$@"; fi
  if [[ "$waited" == 0 ]]; then
    printf 'load-wait: %s waits: the 5-minute load average is %s, at or over %s%s; checking every %ss, at most %s min\n' \
      "$what" "$load" "$max" "$why" "$every" "$max_wait"
  fi
  if calc -v w="$waited" -v m="$max_wait" 'BEGIN { exit !(w >= m * 60) }'; then
    printf 'load-wait: WARNING: %s starts anyway after %s min: the 5-minute load average is still %s (limit %s)\n' \
      "$what" "$max_wait" "$load" "$max"
    start "$@"
  fi
  sleep "$every"
  waited="$(calc -v w="$waited" -v s="$every" 'BEGIN { print w + s }')"
done
