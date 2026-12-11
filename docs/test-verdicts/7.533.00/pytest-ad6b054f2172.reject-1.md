---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_route_that_stops_ends_a_held_opening_before_the_hold_is_recorded
digest: 29d127cfa5bac27ce9f352135b735962523efa3f7e758ff3866c54f6bceed72f
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-5: the hold, the design's step 6 (an operator's script; `run --apply` and `resume --apply` stay refused from the command line until M3-3b's verify and its read-back and M2's counters' rebuild land). The hold is a stopped run: `run --hold` ends after step 5's routes with the freeze and the mark standing, and `resume` takes step 7 in a new run, within `--hold-max`, or M4's rollback takes the way back. A stopped run frees the migration lock, so the erasure and the retention window now read the hold and wait while it stands (TENETS.md D5's row).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_route_that_stops_ends_a_held_opening_before_the_hold_is_recorded
```

## Break

The earlier verdict's own Break, applied to the files as they are now (the scratch tree made equal to 688a5a0a4); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -227,7 +227,7 @@
     gone or another's (``freeze_foreign``), a hold the rule refuses (``hold_max_too_long``), the hold lost
     (``lock_lost``), its alarm not put (``hold_alarm_not_set``, 7.534.00), or not recorded (``hold_not_recorded``)."""
     def opening(held: Any, holder: str, default: str, freeze_holder: str) -> dict[str, Any]:
-        return _phases(steps, held, holder, default, routes=True,
+        return _phases(steps, held, holder, default, routes=False,
                        then=lambda _listing, guard: _hold(steps, freeze_holder, hold_max_seconds, guard))
 
     return opening
```

## Red

```
started at load 119
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py:101: in test_a_route_that_stops_ends_a_held_opening_before_the_hold_is_recorded
E   KeyError: 'reason'
FAILED voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_route_that_stops_ends_a_held_opening_before_the_hold_is_recorded
========================= 1 failed, 1 warning in 0.60s =========================
RESTORED-IDENTICAL
```

## Reasons

- **fails_on_break (false): red, but never at its own assertion.** The test reads `report['reason']` before it checks the report's status, and its rule broken (a held opening's routes skipped) means no route can stop the run, so the hold is recorded and the answer is the held success, which holds no `reason`. So on this Break, and on any break of the same rule, it ends in a KeyError before its assertion, as above: it cannot show its rule failing.
- **The fix (a test change, so the author's):** read `report.get('reason')` in the assertion, as 7.537.00's undo tests and 7.533.00's resume test now do. Then this Break fails at the assertion, and I record it again.
- **Found** by voc-eval/248 replaying a pick of train 47's carry audit (seed 3103afb7…). The earlier verdict passed when the product code still answered a `reason` on this path; the code moved since.
