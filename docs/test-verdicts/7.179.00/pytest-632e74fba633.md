---
item: 7.179.00
test: voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_correction_keeps_the_earlier_file_linked
digest: cadd159f42a901c669686b915a3cf2aa1491d3478ca6ba4d76d371a330420f23
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: c0f32e83c
tree: 628c909ee02614a77588cf38c131edba0968c6a1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A CSV correction that moves an item to a new upload file keeps the earlier file linked (`also_in_files`), in the
correction's own update. Before, the correction overwrote the earlier file's URI, and no erasure listed that file
again.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_correction_keeps_the_earlier_file_linked
```

The command was run on the same scratch tree as this item's other verdicts (ad6e962ef plus 628c909e's 14 staged
lambda files, each `cmp`-equal), with `-c`, `--rootdir` and the node id pointing into it (`<scratch>`).
Interpreter: CPython 3.15.2.

## Break

The correction no longer keeps the earlier file, in the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/csv_updates.py
+++ b/voc-datalake/lambda/shared/csv_updates.py
@@ -122,1 +121,0 @@
-    keep_earlier_file(update, stored, fields.get('s3_raw_uri'), os.environ.get('RAW_DATA_BUCKET', ''))
```

## Red

```
_______________ test_a_correction_keeps_the_earlier_file_linked ________________
<scratch>/voc-datalake/lambda/processor/test/test_reupload_file_links.py:55: in test_a_correction_keeps_the_earlier_file_linked
E   AssertionError: assert ('s3://test-r... app crashes') == ('s3://test-r... app crashes')
E     
E     At index 1 diff: None != {'s3://test-raw-data/raw/csv_upload/2026/01/15/up-1.csv'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_correction_keeps_the_earlier_file_linked
============================== 1 failed in 2.00s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged file), then three runs:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_correction_keeps_the_earlier_file_linked
============================== 1 passed in 1.47s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_correction_keeps_the_earlier_file_linked
============================== 1 passed in 1.42s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_reupload_file_links.py::test_a_correction_keeps_the_earlier_file_linked
============================== 1 passed in 1.45s ===============================
```

## Reasons

- **tests_item**: a corrected row in a second file updates the item's text and file, and the first file
  (`up-1.csv`) stays in `also_in_files`.
- **real_path**: the real processor and `csv_update` on moto; the AWS store is the only fake.
- **fails_on_break**: without `keep_earlier_file`, `also_in_files` is `None`. That is red at its own assertion.
- **not_tautology**: the expected URI and text are literals.
- **stable_3x**: three green runs, 1 passed each.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
