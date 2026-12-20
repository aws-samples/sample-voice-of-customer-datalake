---
item: 7.621.00
test: voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheMergeJob::test_a_window_that_is_no_whole_number_is_a_400_before_any_job[a-bool]
digest: 73676099465bd45f143f51ee5de10cdc46efee3ee29dd8accbc092642d0f2fd3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 4fc16f564
tree: c39796937b13fbc52240bf0dc0143ca38f218ba5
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
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py:478: in test_a_window_that_is_no_whole_number_is_a_400_before_any_job
E   AssertionError: assert (400, 'days must be a number') == (400, 'days m... = all time)')
E     
E     At index 1 diff: 'days must be a number' != 'days must be a whole number from 0 to 999999 (0 = all time)'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py::TestTheMergeJob::test_a_window_that_is_no_whole_number_is_a_400_before_any_job[a-bool]
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_handler_mutation_1_1007.py .  [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

## Reasons

- **Tests the item.** A window that is no whole number is a 400 before any job.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the window's refusal no longer says what a window may be), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.621.00's (voc-mp-d's merge days fix, 12-20 21:20) at 4fc16f564 with 7.621.00's tree.
