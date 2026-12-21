---
item: 7.179.00
test: voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_re_upload_of_the_row_links_its_file_to_the_stored_item
digest: 4030e90997a04aeb6cf23c4323543b1c2f889fcb209ad7a2d1e00da76549b148
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

When a row comes in again in another upload file and is skipped as a duplicate, that file is linked to the stored
item (`also_in_files`), so an erasure of the item lists it. Before, the second file was named by no item and no
erasure listed it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_re_upload_of_the_row_links_its_file_to_the_stored_item
```

The command was run on a scratch tree: ad6e962ef (the commit the change is staged on, a descendant of c0f32e83c)
plus the change's 14 staged lambda files from the final tree 628c909e, each checked byte-equal with `cmp`. `-c`,
`--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The duplicate's skip paths no longer link the file, in the scratch tree:

```diff
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1517,3 +1517,2 @@
-    if processed_item is None:
-        _link_skipped(raw_record, scope)
-        return {"status": "skipped", "reason": "duplicate"}
+    if processed_item is None:  # voc-eval2 break
+        return {"status": "skipped", "reason": "duplicate"}
```

## Red

```
________ test_a_re_upload_of_the_row_links_its_file_to_the_stored_item _________
<scratch>/voc-datalake/lambda/processor/test/test_reupload_file_links.py:26: in test_a_re_upload_of_the_row_links_its_file_to_the_stored_item
    assert (item['s3_raw_uri'], item.get('also_in_files')) == (FIRST, {AGAIN})
E   AssertionError: assert ('s3://test-r...-1.csv', None) == ('s3://test-r...15/up-2.csv'})
E     
E     At index 1 diff: None != {'s3://test-raw-data/raw/csv_upload/2026/01/15/up-2.csv'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_re_upload_of_the_row_links_its_file_to_the_stored_item
============================== 1 failed in 1.99s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_re_upload_of_the_row_links_its_file_to_the_stored_item
============================== 1 passed in 1.91s ===============================
```

```
============================== 1 passed in 1.95s ===============================
```

```
============================== 1 passed in 1.93s ===============================
```

## Reasons

- **tests_item**: the same row arrives in a second upload file through the processor's record handler. The stored
  item keeps its own file and records the second in `also_in_files`, which is what the erasure lists.
- **real_path**: the real processor handler on moto's table and bucket; the AWS store is the only fake.
- **fails_on_break**: without the link on the skip paths, `also_in_files` is `None`. That is red at its own
  assertion.
- **not_tautology**: the expected URIs are the test's own literals.
- **stable_3x**: three green runs, 1 passed each, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
- **Refitted** by voc-eval2/1 at 4876bdbff: the Break above is the earlier one's rule on train 65's code (The duplicate's file link now lives in _write_processed (process_feedback's None reaches it through _processed/_process_and_write); its _link_skipped is dropped); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
