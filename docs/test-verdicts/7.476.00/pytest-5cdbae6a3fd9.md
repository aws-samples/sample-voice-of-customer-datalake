---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_the_mark_names_default_and_default_turns_active_in_one_write
digest: 1a654539af4a84d6bf9c31565dc76b2b5e749d111740c59794c81b60c1c9719c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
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

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_the_mark_names_default_and_default_turns_active_in_one_write
```

## Break

(Refitted to the code as it is now, the same rule: the status move leaves the row migrating, never active.) In `voc-datalake/scripts/workspaces/migrate_mark.py`, `'ExpressionAttributeValues': {':active': ACTIVE, ':migrating': MIGRATING}}},` became `'ExpressionAttributeValues': {':active': MIGRATING, ':migrating': MIGRATING}}},`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -122,7 +122,7 @@
     to it, with its own ``values``): the mark's of default's ``META``, the close's of its listing row."""
     return {'Update': {'TableName': table, 'Key': dict(key), 'UpdateExpression': 'SET #status = :active',
                        'ConditionExpression': condition, 'ExpressionAttributeNames': {'#status': 'status'},
-                       'ExpressionAttributeValues': {':active': ACTIVE, ':from': from_status, **(values or {})}}}
+                       'ExpressionAttributeValues': {':active': MIGRATING, ':from': from_status, **(values or {})}}}
 
 
 def live_hold_check(aggregates_table: str, holder: str, now: datetime) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:68: in test_the_mark_names_default_and_default_turns_active_in_one_write
E   AssertionError: assert ['migrating', 'migrating'] == ['active', 'migrating']
E     
E     At index 0 diff: 'migrating' != 'active'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_the_mark_names_default_and_default_turns_active_in_one_write
========================= 1 failed, 1 warning in 0.91s =========================
```

## Green

After `migrate_mark.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_mark_names_default_and_default_turns_active_in_one_write`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
