---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_its_first_two_refused_runs_hold_the_watermarks_back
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_its_first_two_refused_runs_hold_the_watermarks_back
```



## Break

0 made 1 (line 821).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -818,7 +818,7 @@
         if runs is None:
             return None
         for item_id in dict.fromkeys(str(message.get("id")) for message in messages):
-            runs[item_id] = max(runs.pop(item_id, 0), 0) + 1  # (the newest last; a count below one starts again)
+            runs[item_id] = max(runs.pop(item_id, 1), 0) + 1  # (the newest last; a count below one starts again)
         runs = dict(list(runs.items())[-MAX_REFUSED_IDS:])
         self._put_watermark(REFUSED_RUNS_KEY, json.dumps(runs))
         return runs
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py F      [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py:180: in test_its_first_two_refused_runs_hold_the_watermarks_back
E   assert ([(<class 'Ru...st_id': 'r2'}) == ([(<class 'Ru... '{"r1": 2}'})
E     
E     At index 0 diff: [(<class 'RuntimeError'>, [], []), (<class 'dict'>, [{'status': 'completed', 'items_found': 2, 'completed_at': '2026-12-21T12:00:00.031504+00:00', 'errors': ["r1: dropped, SQS refused it (InvalidMessageContents) on 3 runs in a row; no raw copy was kept by the source's policy (test_source)"]}], [('source=test_source', 1), ('outcome=dropped', 1)])] != [(<class 'RuntimeError'>,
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
