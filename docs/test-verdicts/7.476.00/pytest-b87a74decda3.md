---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_that_lifted_the_freeze_is_reported_lifted
digest: 6a61c31ceaa01bd96ef819fde28524d7085b14f4753ab4165d1ace2dd531e634
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 698db5706011bbda3d798443396de5e31dc25818
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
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

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `lifted_now, kept = (result.get('opening') or {}).get('freeze_lifted') is True, None` became `lifted_now, kept = False, None  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -263,7 +263,7 @@
     if kept == _GONE_UNDER_THE_MARK:
         # lifted only as far as this run saw it: the row gone under the mark, and the opening saying it lifted it
         # (round 3's F3-1: an opening's word alone over a standing row is never read as writes open)
-        lifted_now, kept = (result.get('opening') or {}).get('freeze_lifted') is True, None
+        lifted_now, kept = False, None  # voc-eval3 break
     return {**result, 'freeze_lifted': lifted_now, **({'freeze_kept': kept} if kept else {})}
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__________ test_an_opening_that_lifted_the_freeze_is_reported_lifted ___________
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:104: in test_an_opening_that_lifted_the_freeze_is_reported_lifted
    assert report.get('freeze_lifted') is True
E   AssertionError: assert False is True
E    +  where False = <built-in method get of dict object at 0xe5b68270e840>('freeze_lifted')
E    +    where <built-in method get of dict object at 0xe5b68270e840> = {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get

FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_that_lifted_the_freeze_is_reported_lifted
========================= 1 failed, 43 passed in 1.87s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

`test_an_opening_that_lifted_the_freeze_is_reported_lifted`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
