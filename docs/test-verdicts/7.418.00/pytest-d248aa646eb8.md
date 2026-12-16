---
item: 7.418.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_each_avatar_is_copied_into_its_personas_folder_with_its_metadata
digest: 39ade98280a14955a4ca1dc8d4e59464f4c40b09d40d8080c47710420fbdd523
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

The voc-projects wave: M2's company-personas step copies the deployment's company persona library into default, with each persona's avatar.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_each_avatar_is_copied_into_its_personas_folder_with_its_metadata
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The library's guard gathers no avatar: none is copied, counted or looked at.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2297,7 +2297,7 @@
                 try:
                     project_rules.check_listing_index(row)
                     project_rules.check_objects(row, follows_objects=True)
-                    found = row_objects.moves_of(row, self._ws, self._raw_bucket())
+                    found = []
                 except REFUSALS as refused:
                     raise copier.ItemRefused(name, refused.reason) from refused
                 moves.setdefault(name, []).extend(replace(move, family=name) for move in found)
```

## Red

```
____ test_each_avatar_is_copied_into_its_personas_folder_with_its_metadata _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py:141: in test_each_avatar_is_copied_into_its_personas_folder_with_its_metadata
    assert _keys(deployment) - before == {f'ws/{ws}/{target}' for target in TARGETS.values()}
E   AssertionError: assert set() == {'ws/ws_01M9Z..._b/per_b.png'}
E     
E     Extra items in the right set:
E     'ws/ws_01M9ZBJHEBCHKR60D95DQFK1FD/avatars/per_b/per_b.png'
E     'ws/ws_01M9ZBJHEBCHKR60D95DQFK1FD/avatars/per_a/0123456789abcdef01234567.jpeg'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_each_avatar_is_copied_into_its_personas_folder_with_its_metadata
============================== 1 failed in 1.35s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_each_avatar_is_copied_into_its_personas_folder_with_its_metadata
============================== 1 passed in 1.20s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

## Reasons

- **Tests the item.** Each avatar is copied into its personas folder with its metadata.
- **Real path.** The real operator step (`migrate_copy.py`'s company_personas step, `migration_library.py`, the row-object path) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the library's guard gathers no avatar: none is copied, counted or looked at), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.418.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.418.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.418.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
