---
item: 7.415.00
test: voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_only_a_reports_default_scope_field_is_renamed[ws/default/runs/r1/_gate/g1/record.json-default]
digest: 1fff81652cd8b7c75e4e19c460430b5fe32a3051220a98c47873e7963c6387eb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

3g3-c Option A, E2, rebuilt on the current object copy: M2's engineering-objects step copies the engineering workspace bucket's ws/default/… objects to default's ws/{d}/… in the same bucket.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_only_a_reports_default_scope_field_is_renamed[ws/default/runs/r1/_gate/g1/record.json-default]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

Every object's `"ws": "default"` is renamed, not only a report's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_engineering_objects.py b/voc-datalake/scripts/workspaces/migration_engineering_objects.py
--- a/voc-datalake/scripts/workspaces/migration_engineering_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_engineering_objects.py
@@ -76,7 +76,7 @@
 
 def _scope_named(key: str, value: Any, ws: str) -> Any:
     """A report's top-level ``"ws": "default"`` naming ``ws``; any other value, and any other object's, as it is."""
-    if key.startswith(REPORTS_PREFIX) and isinstance(value, dict) and value.get(SCOPE_FIELD) == SCOPE:
+    if isinstance(value, dict) and value.get(SCOPE_FIELD) == SCOPE:
         return {**value, SCOPE_FIELD: ws}
     return value
 
```

## Red

```
_ test_only_a_reports_default_scope_field_is_renamed[ws/default/runs/r1/_gate/g1/record.json-default] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_engineering_objects.py:102: in test_only_a_reports_default_scope_field_is_renamed
    assert script.eng_objects.moved_body(key, body, WS, script._rescoped) is body
E   assert b'{"n": 1, "ws": "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}' is b'{"n": 1, "ws": "default"}'
E    +  where b'{"n": 1, "ws": "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}' = <function moved_body at 0xf54a5a9fec40>('ws/default/runs/r1/_gate/g1/record.json', b'{"n": 1, "ws": "default"}', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', <function _rescoped at 0xf54a59aeb690>)
E    +    where <function moved_body at 0xf54a5a9fec40> = <module 'migration_engineering_objects' from '<scratch>/voc-datalake/scripts/workspaces/migration_engineering_objects.py'>.moved_body
E    +      where <module 'migration_engineering_objects' from '<scratch>/voc-datalake/scripts/workspaces/migration_engineering_objects.py'> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>.eng_objects
E    +    and   <function _rescoped at 0xf54a59aeb690> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>._rescoped
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_only_a_reports_default_scope_field_is_renamed[ws/default/runs/r1/_gate/g1/record.json-default]
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_only_a_reports_default_scope_field_is_renamed[ws/default/runs/r1/_gate/g1/record.json-default]
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **Tests the item.** Only a reports default scope field is renamed.
- **Real path.** The real operator step (`migrate_copy.py`'s engineering objects plan) and its engine (`migration_engineering_objects.py`, `migration_objects.py`), loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (every object's `"ws": "default"` is renamed, not only a report's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.415.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.415.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.415.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.415.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.415.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
