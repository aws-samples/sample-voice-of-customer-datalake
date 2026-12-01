---
item: 7.207.00
test: voc-datalake/lambda/engineering/codekb/test/test_round2.py::test_the_credential_check_of_a_hostile_megabyte_is_bounded[keyword-run]
digest: 365121803f60d352833a699ec46912b562c8f4de21939d8078ae4e2db9a351db
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 6f7c469d0
tree: 1a457cf716380d53d74b376141f33305a132bb79
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: false
  runs_in_gate: true
---

## Item

The quality gate's credential redaction (`quality_gate/text.py`), which the KB's credential check also uses, took time
that grew with the square of its input. On a long run of name characters, its quoted-value pattern tried every
position: seconds for 10 KB, hours for 1 MB, so "a long diff or a hostile file could hold the gate, and the indexer,
that long". The patterns now try each word once and take the name without backtracking, so a hostile megabyte is
checked in bounded time.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/codekb/test/test_round2.py::test_the_credential_check_of_a_hostile_megabyte_is_bounded[keyword-run]'
```

Run from the root of a scratch tree at 6f7c469d0 (the staged change's base) whose `voc-datalake/lambda` was made equal
to the staged tree (`diff -rq` empty), with `-c`, `--rootdir` and the node id pointing into it (`<scratch>`), and
`-p no:xdist`. Interpreter: CPython 3.15.2.

## Break

The gate's patterns put back as they were before this release (HEAD's `quality_gate/text.py`, restored in the scratch
tree): the unbounded key block, the quoted-value name `[\w.-]*` on both sides of the keyword, and the config line's.

## Red

On the old patterns the test did not finish: it was stopped by the run's own `timeout 300` after 300 s, still
inside `listing._holds_secret('token' * 200_000)`. Its assertion (`time.monotonic() - started < 10`) would be red once
it returned, but only after however long the check takes. On the fixed patterns the same test passes in 0.30 s.

## Reasons

- **stable_3x (false): its oracle is a wall clock.** The test passes when `time.monotonic() - started < 10`.
  - The template allows no wall-clock limit as the evidence of a green run, and every accepted verdict here has held
    to that ("no clock, sleep or wall-clock limit").
  - The repo's `timing` mark (docs/coverage-gate.md) makes such a test run untraced in its own lane, which lowers the
    flake rate. It does not make the clock deterministic: the verdict still rests on how loaded the machine was.
  - The bad build shows the second problem. The author saw red at 31 s; here the old patterns ran over 300 s and were
    stopped. The test reports "too slow" only after the slow run ends, which on a long enough input is never, inside
    any gate's limit.
- **What the release's regression test could be instead (tests first, no clock).** The bug is a pattern shape, so pin
  the shape:
  - A test over `_SECRET_PATTERNS` that every name part next to a keyword is bounded and possessive, or under a
    lookahead with a bound (as the new patterns are). It goes red on the old `[\w.-]*` parts and green on the new
    ones, with no timing at all.
  - Keep `test_the_credential_check_of_a_hostile_megabyte_is_bounded` as the `timing` lane's guard, unregistered: it
    still catches a regression in the gate's run, it just isn't the evaluated evidence.
- **Also worth pinning, as Trust (D5).** The fix narrows what is masked, and the CHANGELOG says so: a key block over
  10,000 characters between its lines, a name whose keyword starts past its 64th character, or a name over 160
  characters is no longer masked by these patterns. A test at each bound (masked at the limit, the documented
  behaviour past it) would hold that trade-off where a later change can see it.
- **tests_item, real_path, not_tautology, runs_in_gate (true).** The test calls the real check on its worst inputs,
  computes nothing it then asserts, and is collected by the gate's `timing` run.
