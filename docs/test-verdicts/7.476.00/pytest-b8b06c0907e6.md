---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_lock_that_is_not_this_runs_live_hold_is_refused
digest: 74230a377f0def05073218733d2492b36467ff7ccbbd0b8c61859c852344bc1b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_lock_that_is_not_this_runs_live_hold_is_refused
```

## Break

The live-hold check of the migration lock passes a lock that was released.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -130,12 +130,12 @@
     released, renewed within ``STALE_AFTER`` (the boundary as shared/migration_lock.py ``holder`` reads it). The
     mark's and the opening's close's (scripts/workspaces/migrate_close.py) one spelling."""
     return {'ConditionCheck': {'TableName': aggregates_table, 'Key': dict(MIGRATION_LOCK_KEY),
-                               'ConditionExpression': ('#job = :holder AND attribute_not_exists(#released) '
-                                                       'AND #locked >= :stale'),
+                               'ConditionExpression': ('#job = :holder '
+                                                       'AND #locked >= :stale AND (attribute_exists(#released) OR attribute_not_exists(#released))'),
                                'ExpressionAttributeNames': {'#job': 'job_id', '#released': 'released_at',
                                                             '#locked': 'locked_at'},
                                'ExpressionAttributeValues': {':holder': holder,
-                                                             ':stale': (now - STALE_AFTER).isoformat()}}}
+                                                             ':stale': (now - STALE_AFTER).isoformat()}}}  # voc-eval break
 
 
 def first_refusal(error: Exception, reasons: tuple[str, ...]) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:119: in test_a_lock_that_is_not_this_runs_live_hold_is_refused
E   AssertionError: assert None == 'lock_lost'
E    +  where None = _write(<module 'migrate_mark' from 'voc-datalake/scripts/workspaces/migrate_mark.py'>, {'workspaces': dynamodb.Table(name='voc-workspaces'), 'aggregates': dynamodb.Table(name='voc-aggregates'), 'default': 'ws_01MA72RNZX7NX4MPW0ARMQKRZR'})
FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_lock_that_is_not_this_runs_live_hold_is_refused
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `migrate_mark.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

## Reasons

`test_a_lock_that_is_not_this_runs_live_hold_is_refused`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.476.00, for its own evaluator, voc-eval3, a pick of the carry's seeded audit: the support-change record carried this entry, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times); the same rule broken at its current place is red at the test's own assertion. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
