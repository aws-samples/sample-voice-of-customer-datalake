---
item: 7.625.00
test: voc-datalake/plugins/app_reviews_ios/ingestor/test_set_aside_cap.py::TestAppReviewsIngestor::test_a_hand_off_counts_the_set_aside_lines_it_cuts
digest: 8afefb08a7bfd4b7400f713b17524db8bf33898336edb9ed506e89a6f989a689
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/app_reviews_ios/ingestor/test_set_aside_cap.py::TestAppReviewsIngestor::test_a_hand_off_counts_the_set_aside_lines_it_cuts
```



## Break

1 made 2 (line 333).

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_utils.py b/voc-datalake/plugins/_shared/app_reviews_utils.py
--- a/voc-datalake/plugins/_shared/app_reviews_utils.py
+++ b/voc-datalake/plugins/_shared/app_reviews_utils.py
@@ -330,7 +330,7 @@
         """Hand ``pending_apps`` to the next part; a failed hand-off ends the run as ``error``."""
         total = self.carried.items_found + items_this_part
         every = [*self.carried.warnings, *self.run_warnings]
-        warnings = every[: MAX_RUN_WARNINGS - 1]
+        warnings = every[: MAX_RUN_WARNINGS - 2]
         # (the set-aside lines the hand-off cuts are counted on, with the ones no part could list)
         unlisted = self.carried.set_aside_unlisted + self.set_aside_unlisted + set_aside_left_out(every[len(warnings):])
         apps = [(self.app_identifier(app), app.name) for app in self.pending_apps]
```

## Red

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_set_aside_cap.py F    [100%]
voc-datalake/plugins/app_reviews_ios/ingestor/test_set_aside_cap.py:46: in test_a_hand_off_counts_the_set_aside_lines_it_cuts
E   assert (18, 4) == (19, 3)
E     
E     At index 0 diff: 18 != 19
E     Use -v to get more diff
FAILED voc-datalake/plugins/app_reviews_ios/ingestor/test_set_aside_cap.py::TestAppReviewsIngestor::test_a_hand_off_counts_the_set_aside_lines_it_cuts
========================= 1 failed, 1 warning in 0.26s =========================
```

## Green

After `app_reviews_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_set_aside_cap.py .    [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_set_aside_cap.py .    [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_set_aside_cap.py .    [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

## Reasons

- **Tests the item.** A hand off counts the set aside lines it cuts.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (1 made 2 (line 333)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
