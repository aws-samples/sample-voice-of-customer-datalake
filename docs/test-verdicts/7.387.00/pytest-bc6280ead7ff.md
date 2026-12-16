---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_no_other_prefix_and_no_noncurrent_version_is_copied
digest: 4d1ff3284ea0b58918b1d2c9b63d5900cabb2b53a8fbe71a6015fb28f06468cb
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

Slice 3h-M2g2 of the migration into default: the object copy (docs/multi-workspace.md, "What moves: the S3 prefixes").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_no_other_prefix_and_no_noncurrent_version_is_copied
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A listing page names no prefix and a key under any prefix is placed below default's, so objects outside the copied prefixes are copied.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -135,7 +135,7 @@
     """The copy's key in default: ``ws/{d}/`` and the key as it is (shared/retention.py ``migration_copy_key``, the
     key an erasure deletes; a folder marker's trailing ``/`` kept). ValueError for a key under neither prefix, or
     with a ``//``, ``.`` or ``..`` segment."""
-    return _under_default(ws, key, tuple(COPY_PREFIXES.values()))
+    return _under_default(ws, key, ('',))  # voc-eval break
 
 
 def _under_default(ws: str, key: str, prefixes: tuple[str, ...]) -> str:
@@ -247,7 +247,7 @@
                  limit: int = PAGE_KEYS) -> tuple[list[Listed], str | None]:
     """One ListObjectsV2 page of ``prefix``'s current objects after the key ``after``, and the last key listed when
     more follow (None at the prefix's end)."""
-    request: dict[str, Any] = {'Bucket': bucket, 'Prefix': prefix, 'MaxKeys': limit}
+    request: dict[str, Any] = {'Bucket': bucket, 'MaxKeys': limit}
     if after:
         request['StartAfter'] = after
     response = s3.list_objects_v2(**request)
```

## Red

```
___________ test_no_other_prefix_and_no_noncurrent_version_is_copied ___________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:144: in test_no_other_prefix_and_no_noncurrent_version_is_copied
    assert not any(key.removeprefix(f'ws/{deployment.ws}/') in NOT_COPIED for key in copies)
E   assert not True
E    +  where True = any(<generator object test_no_other_prefix_and_no_noncurrent_version_is_copied.<locals>.<genexpr> at 0xe8dc64d6b040>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_no_other_prefix_and_no_noncurrent_version_is_copied
============================== 1 failed in 1.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_no_other_prefix_and_no_noncurrent_version_is_copied
============================== 1 passed in 1.42s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

## Reasons

- **Tests the item.** No other prefix and no noncurrent version is copied.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (two walls taken down together: a listing page names no prefix, and a key under any prefix is placed below default's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.387.00: a later carry (voc-mp-c's wave P1 to P5, E1 and voc-mp-d's slices) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, each of its hunks applied in turn to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.387.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now (the prefix check moved into `_under_default`, which the memory-imports and import-processed keys share, so `copy_key` hands it the empty prefix, which every key starts with). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.387.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (2 hunks). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
