---
item: 7.451.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
digest: 2f0ebc1c258c60cab3b4ca4fbd2d2183077c75a7644d812189425bda4fa0dd40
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

The test file run on this break; its section, red at its own assertion:

```
_______ TestTheDeploymentsErasure.test_it_reaches_every_listed_workspace _______
voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py:163: in test_it_reaches_every_listed_workspace
    assert named(agents, WS) == NOBODY
E   AssertionError: assert {'meta': ('42...'avery'), ...} == {'meta': (Non...member'), ...}
E     
E     Differing items:
E     {'log': ('42fc33f9-de5c-4441-ada4-477afc002ca9', 'avery')} != {'log': (None, 'Team member')}
E     {'meta': ('42fc33f9-de5c-4441-ada4-477afc002ca9', '42fc33f9-de5c-4441-ada4-477afc002ca9', 'avery')} != {'meta': (None, None, 'Team member')}
E     {'run': ('42fc33f9-de5c-4441-ada4-477afc002ca9', '42fc33f9-de5c-4441-ada4-477afc002ca9', 'avery')} != {'run': (None, None, 'Team member')}
E     {'current': ('42fc33f9-de5c-4441-ada4-477afc002ca9', 'avery', '42fc33f9-de5c-4441-ada4-477afc002ca9', '42fc33f9-de5c-4441-ada4-477afc002ca9', 'avery')} != {'current': (None, 'Team member', '...
E     
E     ...Full output truncated, use '-vv' to show

FAILED voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
========================= 5 failed, 2 passed in 2.04s ==========================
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

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.60s ===============================
```

## Reasons

`test_it_reaches_every_listed_workspace`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
