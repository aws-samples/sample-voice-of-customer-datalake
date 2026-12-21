---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py::test_the_limit_is_the_queues
digest: e02f20ca244af90a563a73122bfcadc1be0fdc39bbe0aecab8f347cd9e5cbc2a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py::test_the_limit_is_the_queues
```



## Break

The ingestors' message limit goes back to SQS's old 256 KiB, a quarter of the queue's.

```diff
diff --git a/voc-datalake/plugins/_shared/sqs_utils.py b/voc-datalake/plugins/_shared/sqs_utils.py
--- a/voc-datalake/plugins/_shared/sqs_utils.py
+++ b/voc-datalake/plugins/_shared/sqs_utils.py
@@ -83,7 +83,7 @@
 #: The processing queue's limit, in bytes, on one message's body, and SQS's on one batch's bodies together: 1 MiB, the
 #: queue's own (lib/stacks/ingestion-processing-queue.ts ``PROCESSING_QUEUE_MAX_MESSAGE_BYTES``, its
 #: ``maxMessageSizeBytes``; test_sqs_queue_limit.py pins the two equal).
-MAX_MESSAGE_BYTES: Final = 1_048_576
+MAX_MESSAGE_BYTES: Final = 262_144
 #: The code a message over ``MAX_MESSAGE_BYTES`` is refused with here, before any call (SQS would refuse its batch).
 TOO_LONG: Final = "MessageTooLong"
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py F              [100%]
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py:45: in test_the_limit_is_the_queues
E   assert 262144 == 1048576
E    +  where 262144 = sqs_utils.MAX_MESSAGE_BYTES
FAILED voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py::test_the_limit_is_the_queues
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `sqs_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

## Reasons

- **Tests the item.** The limit is the queues.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the ingestors' message limit goes back to SQS's old 256 KiB, a quarter of the queue's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's part 3, the queue limit; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
