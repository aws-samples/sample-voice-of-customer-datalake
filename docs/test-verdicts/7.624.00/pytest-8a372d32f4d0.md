---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_its_first_two_refused_runs_hold_the_watermarks_back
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

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_its_first_two_refused_runs_hold_the_watermarks_back
```



## Break

The line dropped (line 1040).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -1037,7 +1037,6 @@
         last_id = None  # pragma: no mutate  read only by the falsy `if last_id` below; '' is as falsy as None
         total_processed = 0
         # (every watermark the fetch writes waits for the sends: _write_staged_watermarks)
-        self._staged_watermarks = {}
         self._run_item_ids = set()
         self._dropped_ids = set()
         self._dropped_before = set()
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py F      [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py:212: in test_its_first_two_refused_runs_hold_the_watermarks_back
E   assert ([(<class 'Ru... '{"r1": 1}'}) == ([(<class 'Ru... '{"r1": 2}'})
E     
E     At index 0 diff: [(<class 'RuntimeError'>, [], []), (<class 'dict'>, [{'status': 'completed', 'items_found': 0, 'completed_at': '2026-12-21T12:00:00.035787+00:00'}], [])] != [(<class 'RuntimeError'>, [], []), (<class 'RuntimeError'>, [], [])]
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_its_first_two_refused_runs_hold_the_watermarks_back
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

- **Tests the item.** Its first two refused runs hold the watermarks back.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (0 made 1 (line 821)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's fix of voc-lead's WARN, the bound on a refused item with no raw copy; voc-lead 12-21 11:52) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- Recorded again by voc-eval/248 at 956c28fc7 for 7.625.00 (part A moved this test's digest, and its verdict's break no longer places: a mutant of the moved lines).
