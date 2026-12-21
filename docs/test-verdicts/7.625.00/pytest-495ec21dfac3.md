---
item: 7.625.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_a_drop_on_a_run_that_then_failed_is_named_on_the_next
digest: 85190524ae585bc938bea21d3978b81cbab3663f203c89b8b468d5d7cdf9635c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_a_drop_on_a_run_that_then_failed_is_named_on_the_next
```



## Break

1 made 2 (line 783).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -780,7 +780,7 @@
                 if item_id in self._dropped_before:  # (named and counted on the run that dropped it)
                     logger.warning(f"Dropped again: SQS refused {item_id} ({code}); a completed run dropped it before")
                     continue
-                first_drops += 1
+                first_drops += 2
                 logger.exception(f"Dropped: SQS refused {item_id} ({code}) on {runs[item_id]} runs in a row; its "
                                  "source keeps no raw copy")
                 self.report_set_aside(f"{item_id}: dropped, SQS refused it ({code}) on {runs[item_id]} runs in a row; "
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py F      [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py:192: in test_a_drop_on_a_run_that_then_failed_is_named_on_the_next
E   assert ({'status': '..., '{"r0": 4}') == ({'status': '..., '{"r0": 4}')
E     
E     At index 2 diff: [('source=test_source', 2), ('outcome=dropped', 2)] != [('source=test_source', 1), ('outcome=dropped', 1)]
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_a_drop_on_a_run_that_then_failed_is_named_on_the_next
========================= 1 failed, 1 warning in 0.13s =========================
```

## Green

After `base_ingestor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** A drop on a run that then failed is named on the next.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (1 made 2 (line 783)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part A; voc-lead 12-21 15:02) at 956c28fc7 with 7.625.00's working tree.
