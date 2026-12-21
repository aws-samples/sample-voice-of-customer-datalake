---
item: 7.621.00
test: voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheMergeJob::test_a_window_that_is_no_whole_number_is_a_400_before_any_job[a-bool]
digest: 0e8f24002f6a78c91d08d65e3ea6a3fb0394f90725fb24b23ee71ddb1d6351ce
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

A merge's feedback window is checked where it is asked for and where the merger reads it, as a document's is.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheMergeJob::test_a_window_that_is_no_whole_number_is_a_400_before_any_job[a-bool]'
```



## Break

The window's refusal no longer says what a window may be.

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -120,7 +120,7 @@
 
 #: The 400 of a document's or a research's ``days`` window that is no whole number from 0 to 999999 (7.617.00); a
 #: window past the 9999-day cap is read as the cap.
-DAYS_NOT_A_NUMBER_MESSAGE: Final = 'days must be a whole number from 0 to 999999 (0 = all time)'
+DAYS_NOT_A_NUMBER_MESSAGE: Final = 'days must be a number'  # voc-eval break
 #: The 400 of a reprocess's ``days`` that is no integer (settings_handler.py ``_reprocess_days``, which refuses digit
 #: strings too: it starts billed work); its range has a message of its own.
 DAYS_NOT_AN_INTEGER_MESSAGE: Final = 'days must be an integer (0 = all time)'
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py F  [100%]
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py:481: in test_a_window_that_is_no_whole_number_is_a_400_before_any_job
E   AssertionError: assert 'days must be a number' == 'days must be...0 = all time)'
E     
E     - days must be a whole number from 0 to 999999 (0 = all time)
E     + days must be a number
FAILED voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheMergeJob::test_a_window_that_is_no_whole_number_is_a_400_before_any_job[a-bool]
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

## Reasons

- **Tests the item.** A window that is no whole number is a 400 before any job.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the window's refusal no longer says what a window may be), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.621.00's (voc-mp-d's merge days fix, 12-20 21:20) at 4fc16f564 with 7.621.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
