---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py::test_the_cdk_queues_take_the_same_constant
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py::test_the_cdk_queues_take_the_same_constant
```



## Break

The CDK's processing queue limit drifts to 256 KiB while the ingestors' stays 1 MiB.

```diff
diff --git a/voc-datalake/lib/stacks/ingestion-processing-queue.ts b/voc-datalake/lib/stacks/ingestion-processing-queue.ts
--- a/voc-datalake/lib/stacks/ingestion-processing-queue.ts
+++ b/voc-datalake/lib/stacks/ingestion-processing-queue.ts
@@ -16,7 +16,7 @@
  * cannot drift from the ingestors' `MAX_MESSAGE_BYTES` (plugins/_shared/sqs_utils.py, pinned equal by
  * plugins/_shared/test/test_sqs_queue_limit.py), which sets aside a longer message before it is sent.
  */
-export const PROCESSING_QUEUE_MAX_MESSAGE_BYTES = 1_048_576;
+export const PROCESSING_QUEUE_MAX_MESSAGE_BYTES = 262_144;
 
 export interface ProcessingQueuesProps {
   /** The processing queue's physical name, and its DLQ's (the stack's `uniqueName(...)`). */
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py F              [100%]
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py:50: in test_the_cdk_queues_take_the_same_constant
E   AssertionError: assert (<re.Match object; span=(993, 1051), match='export const PROCESSING_QUEUE_MAX_MESSAGE_BYTES => is not None and 262144 == 1048576)
E    +  where 262144 = int('262144')
E    +    where '262144' = <built-in method replace of str object at 0xf86a02f4fb70>('_', '')
E    +      where <built-in method replace of str object at 0xf86a02f4fb70> = '262_144'.replace
E    +        where '262_144' = <built-in method group of re.Match object at 0xf86a03002830>(1)
E    +          where <built-in method group of re.Match object at 0xf86a03002830> = <re.Match object; span=(993, 1051), match='export const PROCESSING_QUEUE_MAX_MESSAGE_BYTES =>.group
E    +  and   1048576 = sqs_utils.MAX_MESSAGE_BYTES
FAILED voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py::test_the_cdk_queues_take_the_same_constant
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `ingestion-processing-queue.ts` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py .              [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

## Reasons

- **Tests the item.** The cdk queues take the same constant.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the CDK's processing queue limit drifts to 256 KiB while the ingestors' stays 1 MiB), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's part 3, the queue limit; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
