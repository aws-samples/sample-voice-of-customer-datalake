---
item: 7.534.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_firing_after_the_lift_emits_nothing
digest: b319d572b5b83a4af0ae49b458d95bc6cfc230eb99b740361b60526f1006a19b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_firing_after_the_lift_emits_nothing
```

## Break

With the freeze row gone (the hold lifted), the check prints the past-max metric anyway.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -183,6 +183,8 @@
         registries.emit(HOLD_PAST_MAX_METRIC, HOLD_UNREAD)
         logger.warning("M3's hold could not be read at its end", extra={'error_type': type(error).__name__})
         raise
+    if row is None:  # voc-eval break
+        registries.emit(HOLD_PAST_MAX_METRIC, HOLD_PAST_MAX)
     if row is None or row.get('holder') != holder or row.get(migration_freeze.HOLD_UNTIL) != until:
         return {'status': 'nothing_to_do'}
     end = migration_freeze.hold_end(row)   # the take's own reader (its cap)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py F   [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py:44: in test_firing_after_the_lift_emits_nothing
E   AssertionError: assert [{'_aws': {'T...dPastMax': 1}] == []
E     
E     Left contains one more item: {'_aws': {'Timestamp': 1797422400222, 'CloudWatchMetrics': [{'Namespace': 'VoC', 'Dimensions': [['service'], ['service...ionHoldPastMax', 'Unit': 'Count'}]}]}, 'service': 'test-voc', 'error_type': 'hold_past_max', 'MigrationHoldPastMax': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_firing_after_the_lift_emits_nothing
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `migration_hold.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

## Reasons

`test_firing_after_the_lift_emits_nothing`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.534.00, for its own evaluator, voc-eval3, whose session was not on this train: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer ends the test at its own assertion (break text found 0 times). The Break is that rule broken at its current place so that it does; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.534.00, taken for voc-eval (voc-lead's 02:00 split of the audit's picks (seed 3103afb7)): a later carry edited this test's file or its chain, which moved its digest.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.534.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
