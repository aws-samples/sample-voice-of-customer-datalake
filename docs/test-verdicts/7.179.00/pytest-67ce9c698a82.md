---
item: 7.179.00
test: voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py::test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in
digest: 0bd5dba106fabd17c4a4761aebeaca756a9b469ce97711f8b85c25a542b69985
verdict: ACCEPT
evaluator: voc-eval/76
author: voc-mp-b/author
sha: 9030a080d
tree: ce5f4de57aa2c98d541b684604dcf376e165ebe6
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An erasure lists the erased item's own whole file and every file it was also in (`also_in_files`) for review.
Before, it listed the item's own file only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py::test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in
```

The command was run on the same scratch tree as this item's other verdicts (ad6e962ef plus 628c909e's 14 staged
lambda files, `cmp`-equal), with `-c`, `--rootdir` and the node id pointing into it (`<scratch>`). Interpreter:
CPython 3.15.2.

## Break

`_whole_upload` takes only the item's own file again (the `linked_keys` loop dropped), in the scratch tree:

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -153,14 +153,6 @@
         first = retention.whole_upload_key(item, self._bucket)
         if first is not None:
             self._one_upload(item, first)
-        for key in raw_file_links.linked_keys(item, self._bucket):
-            if key == first:
-                continue
-            if retention.is_upload_file(item, key):
-                self._one_upload(item, key)
-            else:
-                # (a stored link that is no upload file of the item's own scope: listed, never deleted for it)
-                note_review_file(self._run, key)
         if item.get(raw_file_links.LINKED_FILES_MORE) is True:
             # (more files than the item records: its scope's upload folders are listed for review instead)
             for prefix in raw_file_links.upload_folders(item):
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py F    [100%]
voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py:28: in test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in
E   AssertionError: assert (True, ['raw/...01/up-2.csv']) == (True, ['raw/...01/up-2.csv'])
E     
E     At index 1 diff: ['raw/csv_upload/2026/01/01/up-2.csv'] != ['raw/csv_upload/2026/01/01/up-1.csv', 'raw/csv_upload/2026/01/01/up-2.csv']
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py::test_an_erasure_lists_the_items_file_and_each_file_it_was_also_in
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py .    [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py .    [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_linked_files_review.py .    [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: after the real erasure, the files are kept, and both the item's own file and the file it was also
  in are on the review list.
- **real_path**: the real erasure job on moto; the AWS store is the only fake.
- **fails_on_break**: without the linked keys, only one file is listed. That is red at its own assertion.
- **not_tautology**: the expected keys are the ones the test wrote.
- **stable_3x**: three green runs, 1 passed each.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.

A gap, noted for the author and not part of this test: the final go's should-fix (a stored link that is not an
upload file of the item's own scope is only listed, never sent through `_one_upload`) has no test that pins it. With
it reverted (`if retention.is_upload_file(item, key) or True:`), `test_linked_files_review.py` and
`test_linked_files_past_the_cap.py` still pass, 5/5.
- **Judged again** by voc-eval/76 on tree ce5f4de5 (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
