---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_sqs_set_aside.py::test_a_batch_is_split_by_bytes_so_valid_messages_are_never_refused_whole
digest: 5ce18b182a2c365144e102b04d3ad9a6157d6d926071bbf585ce810e30da3adb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d66fc1a34
tree: 25887c961b6240a9060217009c6c052f3427e417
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_sqs_set_aside.py::test_a_batch_is_split_by_bytes_so_valid_messages_are_never_refused_whole
```



## Break

`or` made `and` (line 149).

```diff
diff --git a/voc-datalake/plugins/_shared/sqs_utils.py b/voc-datalake/plugins/_shared/sqs_utils.py
--- a/voc-datalake/plugins/_shared/sqs_utils.py
+++ b/voc-datalake/plugins/_shared/sqs_utils.py
@@ -146,7 +146,7 @@
     size = 0
     for item in items:
         length = _body_bytes(item)
-        if batch and (len(batch) == _MAX_BATCH_SIZE or size + length > MAX_MESSAGE_BYTES):
+        if batch and (len(batch) == _MAX_BATCH_SIZE and size + length > MAX_MESSAGE_BYTES):
             batches.append(batch)
             batch, size = [], 0
         batch.append(item)
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py F                [100%]
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py:99: in test_a_batch_is_split_by_bytes_so_valid_messages_are_never_refused_whole
E   assert (False, False) == (True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_sqs_set_aside.py::test_a_batch_is_split_by_bytes_so_valid_messages_are_never_refused_whole
========================= 1 failed, 1 warning in 0.12s =========================
```

## Green

After `sqs_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py .                [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py .                [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py .                [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** A batch is split by bytes so valid messages are never refused whole.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`or` made `and` (line 149)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's parts 1-3; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
