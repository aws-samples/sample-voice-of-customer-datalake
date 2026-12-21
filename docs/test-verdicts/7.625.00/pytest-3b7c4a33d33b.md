---
item: 7.625.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_a_dropped_item_that_is_later_sent_ends_its_mark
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_a_dropped_item_that_is_later_sent_ends_its_mark
```



## Break

`not in` made `in` (line 854).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -851,7 +851,7 @@
         if not runs:
             return
         left = {item_id: DROPPED_RUNS if item_id in self._dropped_ids else count for item_id, count in runs.items()
-                if item_id not in self._run_item_ids or item_id in self._dropped_ids}
+                if item_id in self._run_item_ids or item_id in self._dropped_ids}
         if left != runs:
             self.set_watermark(REFUSED_RUNS_KEY, json.dumps(left))
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py F      [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py:206: in test_a_dropped_item_that_is_later_sent_ends_its_mark
E   assert '{"r1": 4}' == '{}'
E     
E     - {}
E     + {"r1": 4}
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_a_dropped_item_that_is_later_sent_ends_its_mark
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
========================= 1 passed, 1 warning in 0.10s =========================
```

## Reasons

- **Tests the item.** A dropped item that is later sent ends its mark.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`not in` made `in` (line 854)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part A; voc-lead 12-21 15:02) at 956c28fc7 with 7.625.00's working tree.
