---
item: 7.451.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
digest: dab9cfbdb728a9bd932b6a53695410e75b68f022a0790295c271e6d06c55836c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
--- a/voc-datalake/lambda/jobs/retention/person_walks.py
+++ b/voc-datalake/lambda/jobs/retention/person_walks.py
@@ -134,1 +134,1 @@
-    starts = (lambda: person_fields.agents_start(tables), lambda: _personas_start(tables),
+    starts = (lambda: None, lambda: _personas_start(tables),  # voc-eval2 break
```

## Red

```
_______ TestTheDeploymentsErasure.test_it_reaches_every_listed_workspace _______
<scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py:163: in test_it_reaches_every_listed_workspace
    assert named(agents, WS) == NOBODY
E   AssertionError: assert {'meta': ('c5...'avery'), ...} == {'meta': (Non...member'), ...}
E     
E     Differing items:
E     {'run': ('c5181330-579e-43db-8ec6-4ec04fa1d4bd', 'c5181330-579e-43db-8ec6-4ec04fa1d4bd', 'avery')} != {'run': (None, None, 'Team member')}
E     {'log': ('c5181330-579e-43db-8ec6-4ec04fa1d4bd', 'avery')} != {'log': (None, 'Team member')}
E     {'revision': ('c5181330-579e-43db-8ec6-4ec04fa1d4bd', 'avery')} != {'revision': (None, 'Team member')}
E     {'current': ('c5181330-579e-43db-8ec6-4ec04fa1d4bd', 'avery', 'c5181330-579e-43db-8ec6-4ec04fa1d4bd', 'c5181330-579e-43db-8ec6-4ec04fa1d4bd', 'avery')} != {'current': (None, 'Team member', 'Team member', None, 'Team member')}
E     {'m...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
============================== 1 failed in 1.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_people_fields.py::TestTheDeploymentsErasure::test_it_reaches_every_listed_workspace
============================== 1 passed in 1.53s ===============================
```

```
============================== 1 passed in 1.45s ===============================
```

```
============================== 1 passed in 1.42s ===============================
```

## Reasons

`test_it_reaches_every_listed_workspace`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Judged at the train, beside the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Refitted** by voc-eval2/1 at 4876bdbff: the Break above is the earlier one's rule on train 65's code (_following gained an engineering argument and its starts tuple's later lines were reshaped; the agents walk's first line is the same and is broken alone); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
