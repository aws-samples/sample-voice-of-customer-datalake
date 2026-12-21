---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py::test_a_message_just_over_the_limit_is_refused_before_any_call_and_set_aside
digest: 635471f4db963388e68c7f675f05395376cffdd28d3c3ef9b6b28b4e12cc9805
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py::test_a_message_just_over_the_limit_is_refused_before_any_call_and_set_aside
```



## Break

The line dropped (line 499).

```diff
diff --git a/voc-datalake/plugins/_shared/sqs_utils.py b/voc-datalake/plugins/_shared/sqs_utils.py
--- a/voc-datalake/plugins/_shared/sqs_utils.py
+++ b/voc-datalake/plugins/_shared/sqs_utils.py
@@ -496,7 +496,6 @@
             kept.append(item)
             continue
         item_id = str(item.get("id", f"idx-{idx}"))
-        state.permanent_failures.append(item_id)
         state.refused.append((item, TOO_LONG))
         logger.warning("SQS message over %d bytes, not sent; item_id=%s label=%s", MAX_MESSAGE_BYTES, item_id,
                        log_label)
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py F              [100%]
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py:60: in test_a_message_just_over_the_limit_is_refused_before_any_call_and_set_aside
E   AssertionError: assert ([], 'NoneType', []) == ([], 'Message...sageTooLong'])
E     
E     At index 1 diff: 'NoneType' != 'MessagesSetAside'
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py::test_a_message_just_over_the_limit_is_refused_before_any_call_and_set_aside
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
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_queue_limit.py .              [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

## Reasons

- **Tests the item.** A message just over the limit is refused before any call and set aside.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the line dropped (line 499)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's parts 1-3; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
