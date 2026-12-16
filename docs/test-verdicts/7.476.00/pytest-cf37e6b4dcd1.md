---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_default_no_longer_migrating_is_refused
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_default_no_longer_migrating_is_refused
```

## Break

(Refitted to the code as it is now, the same rule: the mark turns default active whatever its status.) In `voc-datalake/scripts/workspaces/migrate_mark.py`, `'UpdateExpression': 'SET #status = :active', 'ConditionExpression': '#status = :migrating',` became `'UpdateExpression': 'SET #status = :active', 'ConditionExpression': '#status = :migrating OR #status <> :migrating',`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -98,7 +98,7 @@
         {'Put': {'TableName': workspaces_table, 'Item': dict(row), 'ConditionExpression': 'attribute_not_exists(pk)'}},
         {'ConditionCheck': {'TableName': workspaces_table, 'Key': dict(FREEZE_KEY), **held_freeze(freeze_holder)}},
         live_hold_check(aggregates_table, holder, now),
-        status_move(workspaces_table, {'pk': ws_key(default), 'sk': 'META'}, MIGRATING),
+        status_move(workspaces_table, {'pk': ws_key(default), 'sk': 'META'}, MIGRATING, condition='#status = :from OR #status <> :from'),
     ]
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:127: in test_a_default_no_longer_migrating_is_refused
E   AssertionError: assert None == 'default_not_migrating'
E    +  where None = _write(<module 'migrate_mark' from 'voc-datalake/scripts/workspaces/migrate_mark.py'>, {'workspaces': dynamodb.Table(name='voc-workspaces'), 'aggregates': dynamodb.Table(name='voc-aggregates'), 'default': 'ws_01M9ZBJH7H15WRCQDWMSHMY5V2'})
FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_default_no_longer_migrating_is_refused
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `migrate_mark.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_default_no_longer_migrating_is_refused`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
