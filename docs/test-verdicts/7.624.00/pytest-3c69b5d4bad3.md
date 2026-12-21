---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWithNoRawObjectForAnotherCause::test_a_raw_write_that_failed_is_held_back_on_every_run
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWithNoRawObjectForAnotherCause::test_a_raw_write_that_failed_is_held_back_on_every_run
```



## Break

`True` made `False` (line 753).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -750,7 +750,7 @@
                 elif self._keeps_no_raw_copy(message):
                     unkept.append((message, code))
                 else:
-                    held = True
+                    held = False
             runs = self._count_refused_runs([message for message, _code in unkept])
             if held or runs is None or any(runs[str(message.get("id"))] < MAX_REFUSED_RUNS
                                            for message, _code in unkept):
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py F      [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py:290: in test_a_raw_write_that_failed_is_held_back_on_every_run
E   AssertionError: assert ([(<class 'di...st_id': 'r2'}) == ([(<class 'Ru... [], [])], {})
E     
E     At index 0 diff: [(<class 'dict'>, [{'status': 'completed', 'items_found': 2, 'completed_at': '2026-12-21T12:00:00.025594+00:00'}], []), (<class 'dict'>, [{'status': 'completed', 'items_found': 0, 'completed_at': '2026-12-21T12:00:00.026051+00:00'}], []), (<class 'dict'>, [{'status': 'completed', 'items_found': 0, 'completed_at': '2026-12-21T12:00:00.026471+00:00'}], [])] != [(<class 'Runtim
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWithNoRawObjectForAnotherCause::test_a_raw_write_that_failed_is_held_back_on_every_run
========================= 1 failed, 1 warning in 0.11s =========================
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

- **Tests the item.** A raw write that failed is held back on every run.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`True` made `False` (line 753)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's fix of voc-lead's WARN, the bound on a refused item with no raw copy; voc-lead 12-21 11:52) at d66fc1a34 with 7.624.00's working tree.
