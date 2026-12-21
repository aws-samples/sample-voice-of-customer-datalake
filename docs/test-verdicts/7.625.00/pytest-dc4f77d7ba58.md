---
item: 7.625.00
test: voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py::test_past_its_cap_the_last_line_counts_the_ones_left_out
digest: fb8eb7650a324f8b617872dc532b9bc0668f14a114da288085e7d9f0407f187b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
E   assert (21, "and 6 m...iews/r0.json') == (21, "and 3 m...iews/r0.json')
E     
E     At index 1 diff: "and 6 more set aside (in the run's log)" != "and 3 more set aside (in the run's log)"
E     Use -v to get more diff
FAILED voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py::test_past_its_cap_the_last_line_counts_the_ones_left_out
========================= 1 failed, 1 warning in 0.26s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py . [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/plugins/web_reviews/ingestor/test_web_reviews_run_row_cap.py . [100%]
========================= 1 passed, 1 warning in 0.22s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
