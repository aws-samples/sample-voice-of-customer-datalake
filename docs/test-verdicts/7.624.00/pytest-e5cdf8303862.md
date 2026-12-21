---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_sqs_set_aside.py::test_a_sender_fault_that_is_not_the_messages_own_holds_back[AccessDenied]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/_shared/test/test_sqs_set_aside.py::test_a_sender_fault_that_is_not_the_messages_own_holds_back[AccessDenied]'
```



## Break

The line dropped (line 528).

```diff
diff --git a/voc-datalake/plugins/_shared/sqs_utils.py b/voc-datalake/plugins/_shared/sqs_utils.py
--- a/voc-datalake/plugins/_shared/sqs_utils.py
+++ b/voc-datalake/plugins/_shared/sqs_utils.py
@@ -525,7 +525,6 @@
             failed_ids,
         )
         parts.append(
-            f"{len(failed_ids)} {log_label} item(s) could not be "
             f"enqueued after retries; ids={failed_ids}"
         )
     if state.unattributable_ids:
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py F                [100%]
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py:53: in test_a_sender_fault_that_is_not_the_messages_own_holds_back
E   assert (<class 'Runt...; ids=['i1']") == (<class 'Runt...; ids=['i1']")
E     
E     At index 1 diff: "enqueued after retries; ids=['i1']" != "1 test item(s) could not be enqueued after retries; ids=['i1']"
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_sqs_set_aside.py::test_a_sender_fault_that_is_not_the_messages_own_holds_back[AccessDenied]
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `sqs_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_sqs_set_aside.py .                [100%]
========================= 1 passed, 1 warning in 0.08s =========================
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

- **Tests the item.** A sender fault that is not the messages own holds back.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the line dropped (line 528)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's parts 1-3; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
