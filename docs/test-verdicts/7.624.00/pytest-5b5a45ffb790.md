---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestAnyOtherFailureHoldsTheWatermarksBack::test_a_sender_fault_that_is_not_the_messages_own[AccessDenied]
digest: 21e944e68428c2348b7f161979dce76f994ff63d7bba4b535987e81f2c57a2de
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestAnyOtherFailureHoldsTheWatermarksBack::test_a_sender_fault_that_is_not_the_messages_own[AccessDenied]'
```



## Break

`in` made `not in` (line 264).

```diff
diff --git a/voc-datalake/plugins/_shared/sqs_utils.py b/voc-datalake/plugins/_shared/sqs_utils.py
--- a/voc-datalake/plugins/_shared/sqs_utils.py
+++ b/voc-datalake/plugins/_shared/sqs_utils.py
@@ -261,7 +261,7 @@
     if failed.get("SenderFault", False):
         # Malformed entry: retrying will fail identically.
         state.permanent_failures.append(item_id)
-        if error_code in MESSAGE_FAULT_CODES:  # (the message itself is bad: an ingestor may set it aside)
+        if error_code not in MESSAGE_FAULT_CODES:  # (the message itself is bad: an ingestor may set it aside)
             state.refused.append((failed_item, error_code))
         logger.warning(
             "SQS entry permanently rejected (SenderFault=true); "
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py F      [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py:296: in test_a_sender_fault_that_is_not_the_messages_own
E   AssertionError: assert (<class 'dict...st_id': 'r2'}) == (<class 'Runt...>, [], [], {})
E     
E     At index 0 diff: <class 'dict'> != <class 'RuntimeError'>
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestAnyOtherFailureHoldsTheWatermarksBack::test_a_sender_fault_that_is_not_the_messages_own[AccessDenied]
========================= 1 failed, 1 warning in 0.12s =========================
```

## Green

After `sqs_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** A sender fault that is not the messages own.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`in` made `not in` (line 264)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's parts 1-3; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at d66fc1a34, tree 25887c96): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
