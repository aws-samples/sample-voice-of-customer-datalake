---
item: 7.577.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_engineering_buckets_count_has_its_page_cap
digest: 5365112726f0e02e82586f2713f992d8e39345ecb99fdc27f125d190dded5ca6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

3g3-c Option A's rest, slice 1 (7.577.00, voc-mp-e's working 7.598.00): M1 places the engineering agents' rows and objects as moving; the
engineering workspace bucket is counted by key (`ws/default/` moves by E2's stepped prefix, every workspace's
`ws/<id>/` is shown as kept, anything else is unplaced), and `--max-pages` caps the whole bucket.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_engineering_buckets_count_has_its_page_cap
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 56 (0cee5f603, tree 2dbe9b42f), the
gate's own pinned command; pre-judged GO at 75d64c266 (voc-eval2's 13:42), judged again here.

## Break

`--max-pages` no longer caps the engineering bucket's walk (ten times its pages). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -793,1 +793,1 @@
-    counts = count_versions(s3, bucket, '', MOVES, max_pages, engineering_bucket_split)
+    counts = count_versions(s3, bucket, '', MOVES, max_pages * 10, engineering_bucket_split)
```

## Red

```
_____________ test_the_engineering_buckets_count_has_its_page_cap ______________
<scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py:352: in test_the_engineering_buckets_count_has_its_page_cap
    with pytest.raises(quiet.CapReached):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE CapReached
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_engineering_buckets_count_has_its_page_cap
============================== 1 failed in 1.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_engineering_buckets_count_has_its_page_cap
============================== 1 passed in 1.46s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.40s ===============================
```

## Reasons

- **tests_item**: the test pins one of the slice's rules for the engineering bucket, the one the break breaks.
- **real_path**: it drives `migration_quiet.py`'s (or M1's) own counting over the test's listing fake; what it asserts
  is that code's answer.
- **fails_on_break**: with the break above it fails at `with pytest.raises(quiet.CapReached)`: DID NOT RAISE.
- **not_tautology**: the expected counts and kinds are the test's literals; the break changes only the product line.
- **stable_3x**: three green runs alone on the tree as it is.
- **runs_in_gate**: a pytest of the migration suite, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
