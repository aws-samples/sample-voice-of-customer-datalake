#!/usr/bin/env bash
# The roadmap gate's validate.sh step ("features: roadmap gate (check, tests, lint)"): the registry check, the gate
# program's own tests, ruff and pyright. bash 3.2 compatible, as validate.sh is (no associative arrays).
#
# Two fixes of 7.149.01 (before it, the four were one && chain, and two lint errors in the gate's own code landed):
# - every part runs whatever the others return, then the step fails if any failed, naming each;
# - locally the check compares against the newest base-branch commit this tree contains (git merge-base HEAD
#   origin/voc-multiplayer), not the moving tip: a tree built on an older commit was red by design on every release
#   the tip had added since, so its real problems hid in an expected red. CI checks a merge of the change with the
#   tip, which amounts to the same thing there. FEATURE_GATE_BASE_REF, when set, wins (e.g. origin/voc-multiplayer for
#   an explicit tip check); in CI the default ref stays.
#
# For the step's own tests only: with FEATURE_GATE_STEP_TEST=1, and never in CI, a part's command can be replaced by
# FEATURE_GATE_STEP_CHECK, _TESTS, _RUFF or _PYRIGHT (run from the repository root). Each replaced part is printed, and
# a run with any replaced part exits 3, never 0, so a stray variable can never pass as a gate.
set -uo pipefail
trap 'echo "features: interrupted"; exit 130' INT
trap 'echo "features: terminated"; exit 143' TERM

: "${ROOT:?ROOT is set by validate.sh}" "${CDK:?CDK is set by validate.sh}" "${PYTHON_BIN:?PYTHON_BIN is set by validate.sh}"

in_ci() { [ -n "${CI:-}" ] || [ -n "${GITHUB_ACTIONS:-}" ]; }

if [ -n "${FEATURE_GATE_BASE_REF:-}" ]; then
  base_ref=$FEATURE_GATE_BASE_REF
  base_kind="set"
elif in_ci; then
  base_ref=origin/voc-multiplayer
  base_kind="CI's default"
elif base_ref=$(git -C "$ROOT" merge-base HEAD origin/voc-multiplayer 2>/dev/null) && [ -n "$base_ref" ]; then
  base_kind="this tree's fork point"
else
  base_ref=origin/voc-multiplayer
  base_kind="the tip: no merge-base with origin/voc-multiplayer here (not fetched, or a shallow clone)"
fi
echo "features: base $base_ref ($base_kind)"
strict=""
if git -C "$ROOT" rev-parse --verify --quiet --end-of-options "$base_ref^{commit}" >/dev/null 2>&1; then
  strict=--strict-base
fi
export ROOT CDK PYTHON_BIN FEATURE_GATE_BASE_REF="$base_ref" FEATURE_GATE_STEP_STRICT="$strict"

# Each part's real command reads its inputs from the environment, so none is pasted into the command text.
real_command() {
  case "$1" in
    check) echo '"$PYTHON_BIN" scripts/feature_gate.py check $FEATURE_GATE_STEP_STRICT' ;;
    tests) echo '"$PYTHON_BIN" -m pytest -c scripts/feature_gate/pytest.ini scripts/feature_gate/test' ;;
    ruff) echo 'cd "$CDK" && ruff check --config ruff.toml ../scripts/feature_gate ../scripts/feature_gate.py' ;;
    pyright) echo 'npx pyright --pythonpath "$PYTHON_BIN" -p scripts/feature_gate/pyproject.toml' ;;
  esac
}

# A test's replacement of a part, when allowed and set; nothing otherwise.
override_of() {
  [ "${FEATURE_GATE_STEP_TEST:-}" = 1 ] && ! in_ci || return 0
  case "$1" in
    check) echo "${FEATURE_GATE_STEP_CHECK:-}" ;;
    tests) echo "${FEATURE_GATE_STEP_TESTS:-}" ;;
    ruff) echo "${FEATURE_GATE_STEP_RUFF:-}" ;;
    pyright) echo "${FEATURE_GATE_STEP_PYRIGHT:-}" ;;
  esac
}

failed=""
overridden=""
for part in check tests ruff pyright; do
  command=$(override_of "$part")
  if [ -n "$command" ]; then
    echo "features: $part (overridden for a test)"
    overridden="$overridden $part"
  else
    command=$(real_command "$part")
    echo "features: $part"
  fi
  if ! (cd "$ROOT" && bash -c "$command"); then
    failed="$failed $part"
  fi
done

if [ -n "$failed" ]; then
  echo "features: FAILED:$failed (every part ran; see each one's output above)"
  exit 1
fi
if [ -n "$overridden" ]; then
  echo "features: NOT A GATE: overridden parts:$overridden (a test run; exits 3)"
  exit 3
fi
echo "features: ok (check, tests, ruff, pyright; base $base_ref, $base_kind)"
