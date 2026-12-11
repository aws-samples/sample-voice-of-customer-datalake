---
item: 7.179.00
test: voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_re_upload_of_the_row_links_its_file_to_the_stored_item
digest: e3147f52778c525fab8386bd32c66764eb452473339155d122457fef1a692880
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -1167,7 +1167,6 @@
               if _refreshable(raw_record) else None)
     if stored is None:
         count_metric("DuplicatesSkipped")
-        _link_skipped(raw_record, scope)
         return {"status": "skipped", "reason": "duplicate"}
     return {"status": f"source_update_{_refresh(stored, raw_record, scope)}",
             "feedback_id": processed_item['feedback_id']}
@@ -1346,7 +1346,6 @@
 
         # Skip if duplicate was detected
         if processed_item is None:
-            _link_skipped(raw_record, scope)
             return {"status": "skipped", "reason": "duplicate"}
 
         if not write_to_dynamodb(processed_item, scope):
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
============================== 1 failed in 0.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_re_upload_of_the_row_links_its_file_to_the_stored_item
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.92s ===============================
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
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
