---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_no_other_prefix_and_no_noncurrent_version_is_copied
digest: 8f9a5ae670b2f865d7295175a44c87e95a1818f07ae655ab1887f7d7a1eadf0a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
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

Two walls taken down together: a listing page names no prefix, and a key under any prefix is placed below default's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -128,8 +128,6 @@
     """The copy's key in default: ``ws/{d}/`` and the key as it is (shared/retention.py ``migration_copy_key``, the
     key an erasure deletes; a folder marker's trailing ``/`` kept). ValueError for a key under neither prefix, or
     with a ``//``, ``.`` or ``..`` segment."""
-    if not key.startswith(tuple(COPY_PREFIXES.values())):
-        raise ValueError('only raw/ and silver/ objects are copied')
     if any(part in ('.', '..') for part in key.split('/')) or '//' in key:
         raise ValueError('an object key with a //, . or .. segment is never copied')
     return f'ws/{ws}/{key}'
@@ -148,7 +146,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:144: in test_no_other_prefix_and_no_noncurrent_version_is_copied
E   assert not True
E    +  where True = any(<generator object test_no_other_prefix_and_no_noncurrent_version_is_copied.<locals>.<genexpr> at 0xf7f789b84c40>)
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_no_other_prefix_and_no_noncurrent_version_is_copied
========================= 1 failed, 1 warning in 1.13s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
