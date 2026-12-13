---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_agents_run_is_left_where_it_is
digest: c42fd2279ef095384036a095e90356295b112fdc1675991df66b33a18cf765ea
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
@@ -1608,7 +1608,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:130: in test_an_agents_run_is_left_where_it_is
E   AssertionError: assert ('WS#ws_01M9QMCC4133W75118VHHCNHG8#AGENT#ag_0123456789ab', 'RUN#ar_0123456789abcd') not in {('WS#ws_01M9QMCC4133W75118VHHCNHG8#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...MCC4133W75118VHHCNHG8#AGENT#ag_0123456789ac', 'sk': 'META', 'agent_id': 'ag_0123456789ac', 'name': 'Triage', ...}, ...}
E    +  where {('WS#ws_01M9QMCC4133W75118VHHCNHG8#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...MCC4133W75118VHHCNHG8#AGENT#ag_0123456789ac', 'sk': 'META', 'agent_id': 'ag_0123456789ac', 'name': 'Triage', ...}, ...} = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xea1616c2b950>, meta=<function store_fo...rkspaces'), ag
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_an_agents_run_is_left_where_it_is
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `migrate_copy.py` and `migration_agent_runs.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

An agent's runs are another family (agent_runs, a blocker until 3g3-r): its partition's ``RUN#`` row is never copied, though the agent's ``META`` and history are. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.428.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
