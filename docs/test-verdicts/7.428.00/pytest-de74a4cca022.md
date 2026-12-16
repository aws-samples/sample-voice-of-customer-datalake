---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_agents_run_is_left_where_it_is
digest: 629990e12bdb8f4ce4b02474bf15fc5029db553442b9fbe38420a16ed562be5a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `AGENTS_STEP: ('voc-agents', ('agents',)),; if status not in TERMINAL_RUN_STATUSES:` became `AGENTS_STEP: ('voc-agents', ('agents', 'agent_runs')),  # voc-eval3 break: the agents step takes the runs; if False:  # voc-eval3 break: and any status`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1817,7 +1817,7 @@
     # REV# rows under default's prefix, their listing index's partition too; each partition registered first in
     # default's ``WS#{d}#AGENT_REGISTRY`` (migration_copy.py ``_agents_listing``), which default's hard delete and
     # export read. An agent turned on is copied off (``migration_enabled`` kept for 3g3-r); its runs are agent_runs'.
-    AGENTS_STEP: ('voc-agents', ('agents',)),
+    AGENTS_STEP: ('voc-agents', ('agents', 'agent_runs')),  # voc-eval3 break: the agents step takes the runs
     # The agents' runs (3g3-r1, migration_agent_runs.py): each finished run's row in its agent's partition and its
     # journal under default's prefix; each journal registered first in default's ``WS#{d}#AGENT_REGISTRY``
     # (migration_copy.py ``_runs_listing``), which default's hard delete reads. A run still under way refuses the step.
diff --git a/voc-datalake/scripts/workspaces/migration_agent_runs.py b/voc-datalake/scripts/workspaces/migration_agent_runs.py
--- a/voc-datalake/scripts/workspaces/migration_agent_runs.py
+++ b/voc-datalake/scripts/workspaces/migration_agent_runs.py
@@ -85,6 +85,6 @@
     status = item.get('status')
     if 'gsi1pk' in item or status in ACTIVE_RUN_STATUSES:
         raise _refused(ACTIVE_RUN)
-    if status not in TERMINAL_RUN_STATUSES:
+    if False:  # voc-eval3 break: and any status
         raise _refused(UNKNOWN_RUN_STATUS)
     return item
```

## Red

```
____________________ test_an_agents_run_is_left_where_it_is ____________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:130: in test_an_agents_run_is_left_where_it_is
    assert (f'WS#{ws}#AGENT#{AGENT}', 'RUN#ar_0123456789abcd') not in _copies(deployment)
E   AssertionError: assert ('WS#ws_01M9ZBJH5DAQKVVETEN5FYGVH4#AGENT#ag_0123456789ab', 'RUN#ar_0123456789abcd') not in {('WS#ws_01M9ZBJH5DAQKVVETEN5FYGVH4#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...BJH5DAQKVVETEN5FYGVH4#AGENT#ag_0123456789ac', 'sk': 'META', 'agent_id': 'ag_0123456789ac', 'name': 'Triage', ...}, ...}
E    +  where {('WS#ws_01M9ZBJH5DAQKVVETEN5FYGVH4#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...BJH5DAQKVVETEN5FYGVH4#AGENT#ag_0123456789ac', 'sk': 'META', 'agent_id': 'ag_0123456789ac', 'name': 'Triage', ...}, ...} = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf8b29de0a820>, meta=<function store_fo...rkspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={'voc-agents': dynamodb.Table(name='voc-agents')}))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_agents_run_is_left_where_it_is
============================== 1 failed in 1.17s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_agents_run_is_left_where_it_is
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

## Reasons

An agent's runs are another family (agent_runs, a blocker until 3g3-r): its partition's ``RUN#`` row is never copied, though the agent's ``META`` and history are. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.428.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
