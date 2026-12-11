---
item: 7.451.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_an_archived_agent_is_reached_too
digest: c2f713b38baa8b1d7291a38bd7d355748b3e5daecdac71e54f16fe7f6f8ed421
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_an_archived_agent_is_reached_too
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
_______ TestTheDeploymentsErasure.test_an_archived_agent_is_reached_too ________
voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py:172: in test_an_archived_agent_is_reached_too
    assert named(agents, None)['meta'] == NOBODY['meta']
E   AssertionError: assert ('90638c45-54...4ae', 'avery') == (None, None, 'Team member')
E     
E     At index 0 diff: '90638c45-542a-4d14-b1ba-647bb7d504ae' != None
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_an_archived_agent_is_reached_too
============================== 1 failed in 0.56s ===============================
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

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py .    [100%]

============================== 1 passed in 0.56s ===============================
```

## Reasons

`test_an_archived_agent_is_reached_too`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
