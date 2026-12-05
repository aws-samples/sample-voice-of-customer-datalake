---
item: 7.334.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_an_applied_pass_adds_each_member_under_the_lock_and_counts_by_role
digest: c648e1f932ca76d0c92f73b7930189c4eec03a35070f605f4fc6608478ba3d68
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-d/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_an_applied_pass_adds_each_member_under_the_lock_and_counts_by_role
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

In `migrate_copy.py` line 337, `!=` made `==`: `if done % RENEW_EVERY == 0:  # after the add is counted: a failed renewal never hides it` becomes `if done % RENEW_EVERY != 0:  # after the add is counted: a failed renewal never hides it`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -334,7 +334,7 @@
     for done, (account, role) in enumerate(members, start=1):
         try:
             outcomes.setdefault(store.add_member(ws, account, role), []).append(role)
-            if done % RENEW_EVERY == 0:  # after the add is counted: a failed renewal never hides it
+            if done % RENEW_EVERY != 0:  # after the add is counted: a failed renewal never hides it
                 store.renew_lock(holder)
         except NotFoundError:  # default stopped being the migration's migrating workspace mid-pass
             return report(m1.REFUSED, reason=DEFAULT_NOT_MIGRATING, members=_counts(outcomes), workspace_id=ws)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_members.py:94: in test_an_applied_pass_adds_each_member_under_the_lock_and_counts_by_role
E   AssertionError: assert [('take', 'mi...n-m2-abc123')] == [('take', 'mi...n-m2-abc123')]
E     
E     At index 2 diff: ('renew', 'migration-m2-abc123') != ('add', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sub-eve', 'editor')
E     Left contains 2 more items, first extra item: ('renew', 'migration-m2-abc123')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_an_applied_pass_adds_each_member_under_the_lock_and_counts_by_role
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An applied pass adds each member under the lock and counts by role.
- **Real path.** The real member pass (`migrate_copy.py`, `shared/workspace_members.py`, `shared/workspace.py`) over moto tables and stubbed Cognito listings; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 337, `!=` made `==`: `if done % RENEW_EVERY == 0:  # after the add is counted: a failed renewal never hides it` becomes `if done % RENEW_EVERY != 0:  # after the add is counted: a failed renewal never hides it`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.334.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
