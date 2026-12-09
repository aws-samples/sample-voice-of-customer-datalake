---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_that_stops_is_named_and_keeps_the_freeze
digest: b3bc23d02ea474f11fe51b717d7d0fb5413cec2e6cbff1a395e7ef553e6a2dfd
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_that_stops_is_named_and_keeps_the_freeze
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `if after.get('status') != m1.READY:` became `if False:  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -544,7 +544,7 @@
             return marked                                                  # the start); the check narrows its type
         after = opening(held, holder, str(shown['workspace_id']), str(shown['freeze_holder']))   # steps 5 to 7
         kept = _opening_kept(after)
-        if after.get('status') != m1.READY:
+        if False:  # voc-eval3 break
             # the report keeps ``outcome: mark_written`` (the mark stands) beside the stop's own status and reason
             status, reason = _stopped(after, OPENING_STOPPED)
             return {**marked, 'status': status, 'reason': reason, 'opening_reason': kept.get('reason'),
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___________ test_an_opening_that_stops_is_named_and_keeps_the_freeze ___________
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:171: in test_an_opening_that_stops_is_named_and_keeps_the_freeze
    assert (report.get('status'), report.get('reason'), report.get('opening')) == ('refused', 'opening_stopped',
E   AssertionError: assert ('ready', Non...fted': False}) == ('refused', '...fted': False})
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
----------------------------- Captured stderr call -----------------------------
a mark exists: the freeze row stays, for the opening of writes or the rollback
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_that_stops_is_named_and_keeps_the_freeze
============================== 1 failed in 0.39s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.36s ===============================
```

## Reasons

`test_an_opening_that_stops_is_named_and_keeps_the_freeze`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
