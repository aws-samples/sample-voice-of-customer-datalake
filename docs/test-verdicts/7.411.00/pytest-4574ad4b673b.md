---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_walk_resumed_mid_way_finds_its_objects_already
digest: 740b6495b4b0aff6ee0c229f017e07d253fee7d58fb8063b4f88c851ac0aa4ce
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: f260f3b6c263efdb50dd476d1c767639204ccf8d
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the documents library (the voc-projects wave, P4): its items, slug guards, count and passages into default, each item's objects under ws/{d}/library/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_walk_resumed_mid_way_finds_its_objects_already
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `moves[name] = [move for state in states if state not in self.moved` became `moves[name] = [move for state in states  # voc-eval3 break: no moved filter`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..b0d6f3f6f 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1325,7 +1325,7 @@ class LibraryRegistries:
             for row in family:
                 library_rules.check_row(row, items, now)
             states = [library_rules.state_of(item, items[item]) for item in named[name]]
-            moves[name] = [move for state in states if state not in self.moved
+            moves[name] = [move for state in states  # voc-eval3 break: no moved filter
                            for move in library_rules.moves_of(state[0], self._ws)]
             page_states += states
         self.items, self.moves, self._page_items = items, moves, page_states
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_a_walk_resumed_mid_way_finds_its_objects_already _____________
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:349: in test_a_walk_resumed_mid_way_finds_its_objects_already
    assert (second['outcome'], counts['objects_copied'], counts['objects_already']) == ('copied', 2, 2)
E   AssertionError: assert ('copied', 2, 4) == ('copied', 2, 2)
E     
E     At index 2 diff: 4 != 2
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-07 12:00:00,579+0000","service":"test-shared","workspace_id":"ws_01M986021Z3DDS0S68W91AF2TH"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_walk_resumed_mid_way_finds_its_objects_already
============================== 1 failed in 0.96s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.91s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.81s ===============================
```

## Reasons

The once-a-run set is the run's own: a run that stops after an item's first page (``--max-pages``) and a rerun that resumes from the checkpoint copy each object once, the rerun finding them ``already``. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
