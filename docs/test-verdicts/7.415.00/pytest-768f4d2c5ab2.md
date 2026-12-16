---
item: 7.415.00
test: voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_only_a_key_under_the_old_scope_moves[ws/default/runs/r1/_manifest/v0001.json-ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/runs/r1/_manifest/v0001.json]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_only_a_key_under_the_old_scope_moves[ws/default/runs/r1/_manifest/v0001.json-ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/runs/r1/_manifest/v0001.json]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

A moved key loses everything after the scope (`ws/{d}/`).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_engineering_objects.py b/voc-datalake/scripts/workspaces/migration_engineering_objects.py
--- a/voc-datalake/scripts/workspaces/migration_engineering_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_engineering_objects.py
@@ -60,7 +60,7 @@
         return None
     if any(part in ('.', '..') for part in key.split('/')) or '//' in key:
         raise ValueError('an object key with a //, . or .. segment is never copied')
-    return f'ws/{ws}/{key[len(SOURCE_PREFIX):]}'
+    return f'ws/{ws}/'
 
 
 def rewritten(key: str) -> bool:
```

## Red

```
_ test_only_a_key_under_the_old_scope_moves[ws/default/runs/r1/_manifest/v0001.json-ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/runs/r1/_manifest/v0001.json] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_engineering_objects.py:37: in test_only_a_key_under_the_old_scope_moves
    assert script.eng_objects.moved_key(key, WS) == moved
E   AssertionError: assert 'ws/ws_01JC3Q...X2Y4A5B6C7D8/' == 'ws/ws_01JC3Q...st/v0001.json'
E     
E     - ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/runs/r1/_manifest/v0001.json
E     + ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_only_a_key_under_the_old_scope_moves[ws/default/runs/r1/_manifest/v0001.json-ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/runs/r1/_manifest/v0001.json]
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_only_a_key_under_the_old_scope_moves[ws/default/runs/r1/_manifest/v0001.json-ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/runs/r1/_manifest/v0001.json]
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **Tests the item.** Only a key under the old scope moves.
- **Real path.** The real operator step (`migrate_copy.py`'s engineering objects plan) and its engine (`migration_engineering_objects.py`, `migration_objects.py`), loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a moved key loses everything after the scope (`ws/{d}/`)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.415.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.415.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.415.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.415.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.415.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
