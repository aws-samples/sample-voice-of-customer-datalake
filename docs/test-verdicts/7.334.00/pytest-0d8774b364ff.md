---
item: 7.334.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_makes_the_members_after_create_default_and_frees_the_lock
digest: 998587f1933d54b31bf9e3d27ed4bd83fb6217c63f6757b0031cf8edc0763741
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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

Slice 3h-M2c of the migration into default: the copy's member pass makes default's members from the deployment's groups, under the lock, each add checked against default reading `migrating` and made by the migration, recorded as the migration's; a rerun adds nothing; a member at another role refuses; the rows it writes stay out of "my workspaces" until M3 opens default.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_makes_the_members_after_create_default_and_frees_the_lock
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

In `workspace_members.py` line 475, one condition changed: `return MIGRATION_ALREADY if stored == role else MIGRATION_ROLE_DIFFERS` becomes `return MIGRATION_ALREADY if not stored == role else MIGRATION_ROLE_DIFFERS`.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_members.py b/voc-datalake/lambda/shared/workspace_members.py
--- a/voc-datalake/lambda/shared/workspace_members.py
+++ b/voc-datalake/lambda/shared/workspace_members.py
@@ -487,7 +487,7 @@
     ``MIGRATION_ADDED``. NotFoundError when ``default`` is not the migration's migrating workspace."""
     stored = _stored_role(table, ws, account.sub)
     if stored is not None:
-        return MIGRATION_ALREADY if stored == role else MIGRATION_ROLE_DIFFERS
+        return MIGRATION_ALREADY if not stored == role else MIGRATION_ROLE_DIFFERS
     if _user_row_alone(table, ws, account.sub):  # before the audit row: a rerun must not record an add each time
         return _inconsistent(ws)
     context = WorkspaceContext(ws=ws, role='', name=name, slug=slug, platform_admin=False)
```

## Red

```
___ test_the_store_makes_the_members_after_create_default_and_frees_the_lock ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py:469: in test_the_store_makes_the_members_after_create_default_and_frees_the_lock
    assert again['members'] == {'already_member': {'admin': 1, 'editor': 1}}
E   AssertionError: assert {'role_differ... 'editor': 1}} == {'already_mem... 'editor': 1}}
E     
E     Left contains 1 more item:
E     {'role_differs': {'admin': 1, 'editor': 1}}
E     Right contains 1 more item:
E     {'already_member': {'admin': 1, 'editor': 1}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_makes_the_members_after_create_default_and_frees_the_lock
============================== 1 failed in 2.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_the_store_makes_the_members_after_create_default_and_frees_the_lock
============================== 1 passed in 2.01s ===============================
```

```
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.15s ===============================
```

## Reasons

- **Tests the item.** The store makes the members after create default and frees the lock.
- **Real path.** The real member pass (`migrate_copy.py`, `shared/workspace_members.py`, `shared/workspace.py`) over moto tables and stubbed Cognito listings; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `workspace_members.py` line 475, one condition changed: `return MIGRATION_ALREADY if stored == role else MIGRATION_ROLE_DIFFERS` becomes `return MIGRATION_ALREADY if not stored == role else MIGRATION_ROLE_DIFFERS`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.334.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.334.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.334.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
