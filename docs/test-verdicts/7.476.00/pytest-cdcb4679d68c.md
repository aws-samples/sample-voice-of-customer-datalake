---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_a_summary_of_anything_but_counts_and_digests_is_never_marked
digest: 6bab91bc0a5b0dedd6821b7167d4e59a2a4892d97dc871a076c4a5a5334437be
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_a_summary_of_anything_but_counts_and_digests_is_never_marked
```

## Break

In `voc-datalake/scripts/workspaces/migrate_mark.py`, `if not (is_count or is_digest):` became `if False:  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -73,7 +73,7 @@
             raise ValueError('the summary holds counts and digests only')
         is_count = isinstance(value, int) and not isinstance(value, bool) and value >= 0
         is_digest = isinstance(value, str) and _SUMMARY_DIGEST.fullmatch(value) is not None
-        if not (is_count or is_digest):
+        if False:  # voc-eval3 break
             raise ValueError('the summary holds counts and digests only')
         kept[name] = cast('int | str', value)
     return kept
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py:66: in test_a_summary_of_anything_but_counts_and_digests_is_never_marked
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_a_summary_of_anything_but_counts_and_digests_is_never_marked
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `migrate_mark.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_summary_of_anything_but_counts_and_digests_is_never_marked`: as its name says. Real path: M3's lift and its freeze delete (scripts/workspaces/migrate_cutover.py ``delete_freeze_row``, ``lifted``) on moto's voc-workspaces, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 34 (at 740b2ee67) as 7.476.00, for its own evaluator, as voc-lead's 09:46 split of train 34 gives 7.496.00's re-judged files to voc-eval: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
