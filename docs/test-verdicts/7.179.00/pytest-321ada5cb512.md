---
item: 7.179.00
test: voc-datalake/lambda/processor/test/test_reupload_links_cached_paths.py::test_a_copy_the_idempotency_layer_answers_from_its_first_still_links_its_file
digest: 348c9ae2c21d3609a93362ea5bc3d3d57eb2041b69b29af8d3edeb4966cd5d00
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

Take a copy of a row that the processor's idempotency layer answers from its first processing, where the duplicate
is detected before the put. It still links its upload file to the stored item. This was round 1's blocking
finding: that skip path did not link.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_reupload_links_cached_paths.py::test_a_copy_the_idempotency_layer_answers_from_its_first_still_links_its_file
```

A re-evaluation on tree 08276240. The full validate's jscpd fix reworked this test file, which moved its digest, and
`shared/source_updates.py` dropped an unused parameter. The command was run on the same scratch tree as this item's
other verdicts (ad6e962ef plus the staged lambda files, the reworked test and `source_updates.py` included, each
`cmp`-equal), with `-c`, `--rootdir` and the node id pointing into it (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

Only `_process_record`'s `processed_item is None` path loses its link, in the scratch tree:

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
_ test_a_copy_the_idempotency_layer_answers_from_its_first_still_links_its_file _
<scratch>/voc-datalake/lambda/processor/test/test_reupload_links_cached_paths.py:35: in test_a_copy_the_idempotency_layer_answers_from_its_first_still_links_its_file
    assert (answer, item.get('also_in_files')) == (SKIPPED, {AGAIN})
E   AssertionError: assert ({'status': '...icate'}, None) == ({'status': '...15/up-2.csv'})
E     
E     At index 1 diff: None != {'s3://test-raw-data/raw/csv_upload/2026/01/15/up-2.csv'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/processor/test/test_reupload_links_cached_paths.py::test_a_copy_the_idempotency_layer_answers_from_its_first_still_links_its_file
============================== 1 failed in 2.00s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_reupload_links_cached_paths.py::test_a_copy_the_idempotency_layer_answers_from_its_first_still_links_its_file
============================== 1 passed in 1.91s ===============================
```

```
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 1.93s ===============================
```

## Reasons

- **tests_item**: a second copy answered from the idempotency cache still records its file in the stored item's
  `also_in_files`.
- **real_path**: the real processor with its idempotency layer on moto; the AWS store is the only fake.
- **fails_on_break**: with that one path's link dropped, `also_in_files` is `None`. That is red at its own
  assertion, and only this path's test fails, so the break is precise.
- **not_tautology**: the expected URI is a literal.
- **stable_3x**: three green runs, 1 passed each.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
- **Refitted** by voc-eval2/1 at 4876bdbff: the Break above is the earlier one's rule on train 65's code (The idempotency layer's None answer now goes _processed -> _write_processed(raw, None) (was _process_record's processed_item-is-None path); that _link_skipped is dropped); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
