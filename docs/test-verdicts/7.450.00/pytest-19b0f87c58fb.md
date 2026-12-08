---
item: 7.450.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_rows_only
digest: 4c57dbb53d1057da1ab2c2ba36d14669c3dce21f32514b1b479c210c77d37e32
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 5a86bab0ddc4cfd09c32b5a281c021b9e210b09d
tree: ad970e4a9c0aa941b0adb3156d5503f27019bde1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

VBF-2 part a: an erasure by email now takes the person off Radar's rows that record who saved or started them, in the deployment's scope and every workspace's, default's copies included.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_rows_only
```

## Break

In `voc-datalake/lambda/jobs/retention/board_ballots.py`, `person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)` became `if scope is None:  # voc-eval3 break: workspaces not reached; person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD with voc-mp-j's landing fix staged, tree 605ae714); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/board_ballots.py b/voc-datalake/lambda/jobs/retention/board_ballots.py
index 4b21c9870..2c9429932 100644
--- a/voc-datalake/lambda/jobs/retention/board_ballots.py
+++ b/voc-datalake/lambda/jobs/retention/board_ballots.py
@@ -275,7 +275,8 @@ class BoardBallotEraser(PersonPhase):
             moved = self._board_page(scope, _board_part(carried))
             if moved is not None:
                 return moved
-            person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)
+            if scope is None:  # voc-eval3 break: workspaces not reached
+                person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)
             fields = person_fields.agents_start(self._tables)
         return None if fields is None else {FIELDS_PART: fields}
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ TestAWorkspacesOwnErasure.test_it_reaches_that_workspace_s_rows_only _____
voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py:159: in test_it_reaches_that_workspace_s_rows_only
    assert named(aws, WS) == NOBODY
E   AssertionError: assert {'config': 'a...b887bbbf0ce9'} == {'config': No... 'LAST': None}
E     
E     Differing items:
E     {'config': 'avery'} != {'config': None}
E     {'brands': 'avery'} != {'brands': None}
E     {'LAST': '897f456b-3bc7-4417-85df-b887bbbf0ce9'} != {'LAST': None}
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"WARNING","location":"_first_day:165","message":"Workspace erasure Scans voc-feedback: its workspace names no creation time","timestamp":"2026-12-08 12:00:00,383+0000","service":"test-voc","job_id":"er_00000000c0de","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
WARNING  test-voc:item_walk.py:165 Workspace erasure Scans voc-feedback: its workspace names no creation time
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_rows_only
============================== 1 failed in 0.54s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.53s ===============================
```

## Reasons

`test_it_reaches_that_workspace_s_rows_only`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
