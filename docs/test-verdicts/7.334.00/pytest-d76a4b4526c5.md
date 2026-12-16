---
item: 7.334.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
digest: 1bbe58b255456014fe270012f32716e8e839324d66a711324ae954a63915df84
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

Slice 3h-M2c of the migration into default (docs/multi-workspace.md, "The members"): the copy's member pass makes default's members from the deployment's groups, by an operator script, under the migr…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migrate_copy.py` line 263, one condition changed: `return True` becomes `return False`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -761,7 +761,7 @@
         print(f'the run could not be recorded in the deployment ({m1.s0.error_code(error)}): keep this report',
               file=sys.stderr)
         return False
-    return True
+    return False
 
 
 def _release(store: Store, holder: str) -> bool:
```

## Red

```
_____ test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py:686: in test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
    assert store.record_run(HOLDER, {'step': 'members', 'status': 'ready'})
E   AssertionError: assert False
E    +  where False = <function store_for.<locals>.<lambda> at 0xecab13d6e4b0>('migration-m2-abc123', {'step': 'members', 'status': 'ready'})
E    +    where <function store_for.<locals>.<lambda> at 0xecab13d6e4b0> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xecab13d6dd20>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xecab13d7d010>, object_records=<function store_for.<locals>.<lambda> at 0xecab13d7d0c0>).record_run
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
============================== 1 failed in 1.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

## Reasons

- **Tests the item.** The store wires the release the names the lock and the page cap.
- **Real path.** The real member pass (`scripts/workspaces/migrate_copy.py`, `shared/workspace_members.py`, `shared/migration_lock.py`) over moto tables and the suite's fake store, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected calls, counts and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.334.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
