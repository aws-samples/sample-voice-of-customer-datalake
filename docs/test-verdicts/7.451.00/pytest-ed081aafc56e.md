---
item: 7.451.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
digest: 836a020eb730fac29a4f1723b720566ee6467263b8c9447c9c7d9384a6a1220b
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

VBF-2 part b1: an erasure by email now takes the person off the agents' and workflows' rows that record who created, saved, paused, archived or started them, in the deployment's scope and every works…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
```

## Break

In `voc-datalake/lambda/jobs/retention/board_ballots.py`, `fields = person_fields.agents_start(self._tables)` became `fields = None  # voc-eval3 break: the fix reverted`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD with voc-mp-j's landing fix staged, tree 605ae714); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/board_ballots.py b/voc-datalake/lambda/jobs/retention/board_ballots.py
index 4b21c9870..c2fb2a09d 100644
--- a/voc-datalake/lambda/jobs/retention/board_ballots.py
+++ b/voc-datalake/lambda/jobs/retention/board_ballots.py
@@ -276,7 +276,7 @@ class BoardBallotEraser(PersonPhase):
             if moved is not None:
                 return moved
             person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)
-            fields = person_fields.agents_start(self._tables)
+            fields = None  # voc-eval3 break: the fix reverted
         return None if fields is None else {FIELDS_PART: fields}
 
     def _judge(self, scope: WorkspaceScope | None, item: Mapping[str, Any]) -> None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ TestTheDeploymentsErasure.test_it_reaches_every_listed_workspace _______
voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py:163: in test_it_reaches_every_listed_workspace
    assert named(agents, WS) == NOBODY
E   AssertionError: assert {'meta': ('e6...'avery'), ...} == {'meta': (Non...member'), ...}
E     
E     Differing items:
E     {'run': ('e6d1154c-4427-42e5-884f-3ac78e4325e9', 'e6d1154c-4427-42e5-884f-3ac78e4325e9', 'avery')} != {'run': (None, None, 'Team member')}
E     {'revision': ('e6d1154c-4427-42e5-884f-3ac78e4325e9', 'avery')} != {'revision': (None, 'Team member')}
E     {'meta': ('e6d1154c-4427-42e5-884f-3ac78e4325e9', 'e6d1154c-4427-42e5-884f-3ac78e4325e9', 'avery')} != {'meta': (None, None, 'Team member')}
E     {'current': ('e6d1154c-4427-42e5-884f-3ac78e4325e9', 'avery', 'e6d1154c-4427-42e5-884f-3ac78e4325e9', 'e6d1154c-4427-42e5-884f-3ac78e4325e9', 'avery')} != {'current': (None, 'Team ...
E     
E     ...Full output truncated, use '-vv' to show
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
============================== 1 failed in 0.57s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.57s ===============================
```

## Reasons

`test_it_reaches_every_listed_workspace`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
