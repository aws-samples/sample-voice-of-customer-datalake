---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_agents_run_is_left_where_it_is
digest: 9deab76f0d9df9aa76941527a00a67e91e797a3089529fea0ddfcaa470cde943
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

3h-M2's copy of the deployment's agents and workflows into default (their runs stay a blocker until 3g3-r).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_agents_run_is_left_where_it_is
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `AGENTS_STEP: ('voc-agents', ('agents',)),` became `AGENTS_STEP: ('voc-agents', ('agents', 'agent_runs')),  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 5ef671886..3b6e15232 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -929,7 +929,7 @@ COPY_STEPS: Final[Mapping[str, tuple[str, tuple[str, ...]]]] = {
     # REV# rows under default's prefix, their listing index's partition too; each partition registered first in
     # default's ``WS#{d}#AGENT_REGISTRY`` (migration_copy.py ``_agents_listing``), which default's hard delete and
     # export read. An agent turned on is copied off (``migration_enabled`` kept for 3g3-r); its runs are agent_runs'.
-    AGENTS_STEP: ('voc-agents', ('agents',)),
+    AGENTS_STEP: ('voc-agents', ('agents', 'agent_runs')),  # voc-eval3 break
     # The prioritization board (migration_board.py): its rows, ballots (a room's too), scoring setup and legacy
     # scores, one partition moved to ``WS#{d}#PRIORITIZATION`` as it is, which default's hard delete sweeps whole
     # and the erasure walks: nothing listed.
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____________________ test_an_agents_run_is_left_where_it_is ____________________
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:130: in test_an_agents_run_is_left_where_it_is
    assert (f'WS#{ws}#AGENT#{AGENT}', 'RUN#ar_0123456789abcd') not in _copies(deployment)
E   AssertionError: assert ('WS#ws_01M9860B9JVN1HXC82H3CJQ4TF#AGENT#ag_0123456789ab', 'RUN#ar_0123456789abcd') not in {('WS#ws_01M9860B9JVN1HXC82H3CJQ4TF#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...60B9JVN1HXC82H3CJQ4TF#AGENT#ag_0123456789ac', 'sk': 'META', 'agent_id': 'ag_0123456789ac', 'name': 'Triage', ...}, ...}
E    +  where {('WS#ws_01M9860B9JVN1HXC82H3CJQ4TF#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...60B9JVN1HXC82H3CJQ4TF#AGENT#ag_0123456789ac', 'sk': 'META', 'agent_id': 'ag_0123456789ac', 'name': 'Triage', ...}, ...} = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xee302b9d6b90>, meta=<function store_fo...rkspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={'voc-agents': dynamodb.Table(name='voc-agents')}))

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_agents_run_is_left_where_it_is
======================== 3 failed, 120 passed in 23.31s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.71s ===============================
```

## Reasons

An agent's runs are another family (agent_runs, a blocker until 3g3-r): its partition's ``RUN#`` row is never copied, though the agent's ``META`` and history are. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
