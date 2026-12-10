---
item: 7.534.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_an_event_naming_no_hold_reads_nothing
digest: 7d3cbeaab0e72e5adf3addb47d80d5ae9537ae466876aba53c38034fc9f67fec
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over: the alarm at the hold's end (the design's step 6; decided 2026-12-10). `run --hold` puts one one-time EventBridge Scheduler entry at the hold's end; voc-retention's check raises an alarm only if the hold still stands then. It costs nothing unless a hold outlives its end: then one invocation. The cut-over's `run --apply` and `resume --apply` stay refused.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_an_event_naming_no_hold_reads_nothing
```

## Break

An event naming no hold (no holder or no end) still reads the freeze row; only a missing voc-workspaces skips it.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -165,7 +165,7 @@
     ``nothing_to_do`` (an event naming no hold, no voc-workspaces, the row gone or another's, a hold recorded again
     since, or the end still ahead). A failed read is counted (``HOLD_UNREAD``), then raises."""
     holder, until = event.get('freeze_holder'), event.get('hold_until')
-    if workspaces is None or not isinstance(holder, str) or migration_freeze.aware_time(until) is None:
+    if workspaces is None:  # voc-eval break
         # 7.540.00: no hold named, or an end that cannot be read (none, or no time): nothing to read
         return {'status': 'nothing_to_do'}
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py F   [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py:93: in test_an_event_naming_no_hold_reads_nothing
E   AssertionError: Expected 'get_item' to not have been called. Called 3 times.
E   Calls: [call(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True, ProjectionExpression='pk, sk, holder, held_at, hold_until'),
E    call().get('Item'),
E    call().get().__bool__(),
E    call().get().get('holder'),
E    call().get().get().__bool__(),
E    call().get().get().__str__(),
E    call(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True, ProjectionExpression='pk, sk, holder, held_at, hold_until'),
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_an_event_naming_no_hold_reads_nothing
```

## Green

After `migration_hold.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.11s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_an_event_naming_no_hold_reads_nothing`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.534.00, for its own evaluator, voc-eval3, whose session was not on this train: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer ends the test at its own assertion (break text found 0 times). The Break is that rule broken at its current place so that it does; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
