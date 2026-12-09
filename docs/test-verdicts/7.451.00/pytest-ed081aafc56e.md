---
item: 7.451.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
digest: 12958ce035f33203707b3f25b397f505fe7d52e9a4f9e24356bb7edecb156bc4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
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

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) In `voc-datalake/lambda/jobs/retention/board_ballots.py`, `fields = person_fields.agents_start(self._tables)` became `fields = None  # voc-eval3 break: the fix reverted`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD with voc-mp-j's landing fix staged, tree 605ae714); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_walks.py b/voc-datalake/lambda/jobs/retention/person_walks.py
index 27d59654f..e29110f22 100644
--- a/voc-datalake/lambda/jobs/retention/person_walks.py
+++ b/voc-datalake/lambda/jobs/retention/person_walks.py
@@ -123,7 +123,7 @@ def scope_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceS
 
 def _following(tables: Mapping[str, Any], scope: WorkspaceScope | None, after: int) -> dict[str, Any] | None:
     """The first walk after the ``after``-th that applies to the scope, as its part; None when none does."""
-    starts = (lambda: person_fields.agents_start(tables), lambda: _personas_start(tables),
+    starts = (lambda: None, lambda: _personas_start(tables),  # voc-eval3 break: the agents walk skipped
               lambda: _plans_start(tables, scope), lambda: engineering_actors.actors_start(tables, scope))
     for index in range(after + 1, len(_ORDER)):
         start = starts[index]()
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ TestTheDeploymentsErasure.test_it_reaches_every_listed_workspace _______
voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py:163: in test_it_reaches_every_listed_workspace
    assert named(agents, WS) == NOBODY
E   AssertionError: assert {'meta': ('01...'avery'), ...} == {'meta': (Non...member'), ...}
E     
E     Differing items:
E     {'revision': ('01a0f55c-b893-4a04-93b2-e900489d9e98', 'avery')} != {'revision': (None, 'Team member')}
E     {'current': ('01a0f55c-b893-4a04-93b2-e900489d9e98', 'avery', '01a0f55c-b893-4a04-93b2-e900489d9e98', '01a0f55c-b893-4a04-93b2-e900489d9e98', 'avery')} != {'current': (None, 'Team member', 'Team member', None, 'Team member')}
E     {'log': ('01a0f55c-b893-4a04-93b2-e900489d9e98', 'avery')} != {'log': (None, 'Team member')}
E     {'run': ('01a0f55c-b893-4a04-93b2-e900489d9e98', '01a0f55c-b893-4a04-93b2-e900489d9e98', 'avery')} != {'run': (None, None, 'Team member')}
E     {'m...
E     
E     ...Full output truncated, use '-vv' to show
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
============================== 1 failed in 0.69s ===============================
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

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.62s ===============================
```

## Reasons

`test_it_reaches_every_listed_workspace`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
