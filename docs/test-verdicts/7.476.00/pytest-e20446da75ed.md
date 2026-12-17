---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_seams_reason_that_is_no_code_is_kept_as_unnamed
digest: e080a284cfd22e2430dea631757db365902cc0d2e338b661ee42cb66c553f7d7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_seams_reason_that_is_no_code_is_kept_as_unnamed
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `return value if isinstance(value, str) and _REASON_CODE.fullmatch(value) else 'unnamed'` became `return str(value)  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -750,7 +750,7 @@
     """A seam's value as the report and the run's record keep it: a code, else ``unnamed``; None stays None."""
     if value is None:
         return None
-    return value if isinstance(value, str) and _REASON_CODE.fullmatch(value) else 'unnamed'
+    return str(value)  # voc-eval3 break
 
 
 def _why(answer: Mapping[str, Any]) -> str | None:
```

## Red

```
____________ test_a_seams_reason_that_is_no_code_is_kept_as_unnamed ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:125: in test_a_seams_reason_that_is_no_code_is_kept_as_unnamed
    assert report.get('verify_reason') == 'unnamed'   # never a message in the run's record
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'jane@example.com did this' == 'unnamed'
E     
E     - unnamed
E     + jane@example.com did this
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_seams_reason_that_is_no_code_is_kept_as_unnamed
============================== 1 failed in 1.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_seams_reason_that_is_no_code_is_kept_as_unnamed
============================== 1 passed in 1.60s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

## Reasons

`test_a_seams_reason_that_is_no_code_is_kept_as_unnamed`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.476.00, for its own evaluator, voc-eval3: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_mark.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
