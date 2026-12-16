---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held[no-expiry]
digest: c08d44b3944e3883085c7d2999777ca9caf9469827e9dd5615dcc211bac04775
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's three new copy steps (7.427.00-7.429.00) held to voc-eval3's reading (2026-12-07 20:09) and to their first full validate: the board refuses a row whose project default does not hold, the agen…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held[no-expiry]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar.py`, `if isinstance(value, bool) or not isinstance(value, int | Decimal | str):` became `if isinstance(value, bool):; return sys.maxsize; if value is None:; return 0  # voc-eval3 break: a lock with no expires_at read as expired; if not isinstance(value, int | Decimal | str):`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar.py b/voc-datalake/scripts/workspaces/migration_radar.py
index 9585855d5..a0bb96037 100644
--- a/voc-datalake/scripts/workspaces/migration_radar.py
+++ b/voc-datalake/scripts/workspaces/migration_radar.py
@@ -131,7 +131,11 @@
     """A lock's ``expires_at`` as whole seconds; a lock with none, or one not a number, counts as held (never read as
     expired: the step refuses rather than copy under a scan it cannot tell has ended)."""
     value = row.get('expires_at')
-    if isinstance(value, bool) or not isinstance(value, int | Decimal | str):
+    if isinstance(value, bool):
+        return sys.maxsize
+    if value is None:
+        return 0  # voc-eval3 break: a lock with no expires_at read as expired
+    if not isinstance(value, int | Decimal | str):
         return sys.maxsize
     try:
         return int(value)
```

## Red

```
_ test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held[no-expiry] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:219: in test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held
    assert (report['status'], report.get('reason')) == ('refused', 'radar_scan_running'), report
E   AssertionError: {'status': 'ready', 'step': 'radar', 'applied': True, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('ready', None) == ('refused', '...scan_running')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held[no-expiry]
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held[no-expiry]
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

## Reasons

A lock the step cannot tell has ended is never read as expired (migration_radar.py ``_expires``). This case: `no-expiry`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
