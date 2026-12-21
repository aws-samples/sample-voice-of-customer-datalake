---
item: 7.625.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py::test_past_its_cap_the_last_line_counts_the_ones_left_out
digest: de2addaefe10d95e809eea503801057bcb6f7a0fc06d80b8db7135be81d89869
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py::test_past_its_cap_the_last_line_counts_the_ones_left_out
```



## Break

1 made 2 (line 193).

```diff
diff --git a/voc-datalake/plugins/web_reviews/ingestor/handler.py b/voc-datalake/plugins/web_reviews/ingestor/handler.py
--- a/voc-datalake/plugins/web_reviews/ingestor/handler.py
+++ b/voc-datalake/plugins/web_reviews/ingestor/handler.py
@@ -190,7 +190,7 @@
         if len(self.run_errors) < MAX_RUN_ERRORS:
             self.run_errors.append(line)
         else:
-            self._set_aside_unlisted += 1
+            self._set_aside_unlisted += 2
 
     def _note_read(self, target: WebTarget, steps: list[StepReport], sent: int, cascade: Cascade | None = None) -> None:
         if len(self.reads) < MAX_RUN_READS:
```

## Red

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py F [100%]
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py:30: in test_past_its_cap_the_last_line_counts_the_ones_left_out
E   assert (20, "and 7 m...iews/r0.json') == (20, "and 4 m...iews/r0.json')
E     
E     At index 1 diff: "and 7 more set aside (in the run's log)" != "and 4 more set aside (in the run's log)"
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py::test_past_its_cap_the_last_line_counts_the_ones_left_out
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** Past its cap the last line counts the ones left out.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (1 made 2 (line 193)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
