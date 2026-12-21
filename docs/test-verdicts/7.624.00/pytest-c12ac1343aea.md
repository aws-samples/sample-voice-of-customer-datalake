---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_sqs_set_aside.py::test_the_codes_are_the_ones_that_mean_the_message_is_bad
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_sqs_set_aside.py::test_the_codes_are_the_ones_that_mean_the_message_is_bad
```



## Break

The two attribute codes leave the set of codes that mean the message itself is bad.

```diff
diff --git a/voc-datalake/plugins/_shared/sqs_utils.py b/voc-datalake/plugins/_shared/sqs_utils.py
--- a/voc-datalake/plugins/_shared/sqs_utils.py
+++ b/voc-datalake/plugins/_shared/sqs_utils.py
@@ -78,7 +78,6 @@
 #: key's error, a code not listed): it holds an ingestor's watermarks back (``BaseIngestor``).
 MESSAGE_FAULT_CODES: Final = frozenset({
     "InvalidMessageContents", "InvalidParameterValue", "MessageTooLong", "MessageTooLarge",
-    "InvalidAttributeName", "InvalidAttributeValue",
 })
 #: The processing queue's limit, in bytes, on one message's body, and SQS's on one batch's bodies together: 1 MiB, the
 #: queue's own (lib/stacks/ingestion-processing-queue.ts ``PROCESSING_QUEUE_MAX_MESSAGE_BYTES``, its
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py F                [100%]
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py:39: in test_the_codes_are_the_ones_that_mean_the_message_is_bad
E   AssertionError: assert frozenset({'I...sageTooLong'}) == frozenset({'I...sageTooLong'})
E     
E     Extra items in the right set:
E     'InvalidAttributeValue'
E     'InvalidAttributeName'
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_sqs_set_aside.py::test_the_codes_are_the_ones_that_mean_the_message_is_bad
========================= 1 failed, 1 warning in 0.11s =========================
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
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py .                [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

## Reasons

- **Tests the item.** The codes are the ones that mean the message is bad.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the two attribute codes leave the set of codes that mean the message itself is bad), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's part 2, set aside; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
