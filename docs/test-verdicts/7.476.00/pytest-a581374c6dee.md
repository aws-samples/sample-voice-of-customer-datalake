---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_read_that_fails_before_the_mark_is_sent_lifts_as_any_fault
digest: b3bc23d02ea474f11fe51b717d7d0fb5413cec2e6cbff1a395e7ef553e6a2dfd
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 740b2ee67
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_read_that_fails_before_the_mark_is_sent_lifts_as_any_fault
```

## Break

mark_held no longer reads the mark again (`if store.mark_row() is not None:` made `if False:`), so the third mark read that fails is not mark_held's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -598,7 +598,7 @@
     (``summary_invalid``) or the transaction's own conditions fail. ``marking['unanswered']`` is True only while the
     transaction is out (set just around it): a raise there leaves its outcome unknown, so the caller keeps the
     freeze."""
-    if store.mark_row() is not None:
+    if False:  # voc-eval break
         return report(m1.REFUSED, reason=MARKED, **shown)
     default = str(shown.get('workspace_id') or '')
     if not is_workspace_id(default):   # 7.496.00 (voc-lead's nit on 7.476.00): its own name, before META's read
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:342: in test_a_read_that_fails_before_the_mark_is_sent_lifts_as_any_fault
E   Failed: DID NOT RAISE TimeoutError
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_read_that_fails_before_the_mark_is_sent_lifts_as_any_fault
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_read_that_fails_before_the_mark_is_sent_lifts_as_any_fault`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 34 (at 740b2ee67) as 7.476.00, for its own evaluator (voc-lead's 09:46 split gives 7.496.00's re-judged files to voc-eval): 7.496.00 edited this test's file or its chain, which moved its digest, and the code it breaks. This Break is the earlier one's rule on the code as it is now (refitted). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
