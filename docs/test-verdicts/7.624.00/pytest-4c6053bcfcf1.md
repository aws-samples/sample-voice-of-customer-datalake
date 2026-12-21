---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py::TestARunThatFailsMovesNoWatermark::test_a_failed_last_send_writes_none_and_the_next_run_reads_them_again
digest: f307e83e7d71db079130f577acc39f6cc66ffd3b38766b39f61a578635c9f5d5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 24fc181d1
tree: b1fb598e0d0c92e11783e21b446a580cd7d4241f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py::TestARunThatFailsMovesNoWatermark::test_a_failed_last_send_writes_none_and_the_next_run_reads_them_again
```



## Break

`==` made `!=` (line 149).

```diff
diff --git a/voc-datalake/plugins/_shared/sqs_utils.py b/voc-datalake/plugins/_shared/sqs_utils.py
--- a/voc-datalake/plugins/_shared/sqs_utils.py
+++ b/voc-datalake/plugins/_shared/sqs_utils.py
@@ -146,7 +146,7 @@
     size = 0
     for item in items:
         length = _body_bytes(item)
-        if batch and (len(batch) == _MAX_BATCH_SIZE or size + length > MAX_MESSAGE_BYTES):
+        if batch and (len(batch) != _MAX_BATCH_SIZE or size + length > MAX_MESSAGE_BYTES):
             batches.append(batch)
             batch, size = [], 0
         batch.append(item)
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py F [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py:118: in test_a_failed_last_send_writes_none_and_the_next_run_reads_them_again
E   AssertionError: assert ([], True, {'...st_id': None}) == (['r0', 'r1']...st_id': None})
E     
E     At index 0 diff: [] != ['r0', 'r1']
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py::TestARunThatFailsMovesNoWatermark::test_a_failed_last_send_writes_none_and_the_next_run_reads_them_again
========================= 1 failed, 1 warning in 0.12s =========================
```

## Green

After `sqs_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_unsent_watermarks.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** A failed last send writes none and the next run reads them again.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`==` made `!=` (line 149)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's parts 1-3; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
