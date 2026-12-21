---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_beside_one_set_aside_each_is_counted_in_its_own_series
digest: a81e1a96b166d3c2930aed6185c77260e093336f5e3f1b7d4c06b1ab264b34f8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_beside_one_set_aside_each_is_counted_in_its_own_series
```



## Break

`in` made `not in` (line 771).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -768,7 +768,7 @@
                 item_id = str(message.get("id"))
                 logger.exception(f"Dropped: SQS refused {item_id} ({code}) on {runs[item_id]} runs in a row; its "
                                  "source keeps no raw copy")
-                self.report_set_aside(f"{item_id}: dropped, SQS refused it ({code}) on {runs[item_id]} runs in a row; "
+                self.report_set_aside(f"{item_id}: dropped, SQS refused it ({code}) on {runs[item_id]} runs not in a row; "
                                       f"no raw copy was kept by the source's policy ({self._source_of(message)})")
             if kept:
                 self._count_set_aside(len(kept))
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py F      [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py:190: in test_beside_one_set_aside_each_is_counted_in_its_own_series
E   AssertionError: assert ({'status': '...dropped', 1)]) == ({'status': '...dropped', 1)])
E     
E     At index 1 diff: ['r0: set aside, SQS refused it (MessageTooLong)', 'r1: dropped, SQS refused it (MessageTooLong) on 3 runs not in a row'] != ['r0: set aside, SQS refused it (MessageTooLong)', 'r1: dropped, SQS refused it (MessageTooLong) on 3 runs in a row']
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_beside_one_set_aside_each_is_counted_in_its_own_series
========================= 1 failed, 1 warning in 0.12s =========================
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
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** Beside one set aside each is counted in its own series.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`in` made `not in` (line 771)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's fix of voc-lead's WARN, the bound on a refused item with no raw copy; voc-lead 12-21 11:52) at d66fc1a34 with 7.624.00's working tree.
