---
item: 7.450.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_rows_only
digest: 8c6a520925e7c3b7b4a0f57f0b6ad4acd9c3714ec89f6dec3c0a1c049ebede21
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 605ae7140e74d9c89ba9cd85af09c48d987d4b60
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

The test file run on this break; its section, red at its own assertion:

```
_____ TestAWorkspacesOwnErasure.test_it_reaches_that_workspace_s_rows_only _____
voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py:159: in test_it_reaches_that_workspace_s_rows_only
    assert named(aws, WS) == NOBODY
E   AssertionError: assert {'config': 'a...51ef413b44e1'} == {'config': No... 'LAST': None}
E     
E     Differing items:
E     {'config': 'avery'} != {'config': None}
E     {'brands': 'avery'} != {'brands': None}
E     {'LAST': 'eb1e0c66-a82e-48cc-9b82-51ef413b44e1'} != {'LAST': None}
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py::TestAWorkspacesOwnErasure::test_it_reaches_that_workspace_s_rows_only
========================= 2 failed, 5 passed in 1.76s ==========================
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

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 1.09s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 1.13s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_radar_people_fields.py .    [100%]

============================== 1 passed in 0.87s ===============================
```

## Reasons

`test_it_reaches_that_workspace_s_rows_only`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
