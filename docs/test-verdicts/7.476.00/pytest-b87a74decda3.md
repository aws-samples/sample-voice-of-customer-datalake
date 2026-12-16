---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_that_lifted_the_freeze_is_reported_lifted
digest: 17de525d3905090f41fe5a2a8297d0aa8be432d46f8f564525564da50d16f1a1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_that_lifted_the_freeze_is_reported_lifted
```

## Break

(Refitted to the code as it is now, the same rule: an opening that lifted the freeze is never reported lifted.) In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `lifted_now, kept = (result.get('opening') or {}).get('freeze_lifted') is True, None` became `lifted_now, kept = False, None  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -368,7 +368,7 @@
         # the close deletes the row under a mark, so this run's own read of it gone is the lift); round 3's F3-1: an
         # opening's word alone over a standing row is never read as writes open
         opening = result.get('opening') or {}
-        lifted_now = opening.get('freeze_lifted') is True or 'freeze_state' in opening
+        lifted_now = False  # voc-eval3 break
         kept = None
     # 7.603.00 (j): the freeze check goes with the row (the close's lift too); one left fires, finds it gone, prints
     # nothing
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:105: in test_an_opening_that_lifted_the_freeze_is_reported_lifted
E   AssertionError: assert False is True
E    +  where False = <built-in method get of dict object at 0xfe4e2088edc0>('freeze_lifted')
E    +    where <built-in method get of dict object at 0xfe4e2088edc0> = {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_that_lifted_the_freeze_is_reported_lifted
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

## Reasons

`test_an_opening_that_lifted_the_freeze_is_reported_lifted`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.476.00, for its own evaluator, voc-eval3: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_mark.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change, with only the context that places it once in today's file (the lines around it moved); the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
