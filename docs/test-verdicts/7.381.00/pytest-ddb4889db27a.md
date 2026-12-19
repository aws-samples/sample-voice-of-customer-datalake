---
item: 7.381.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py::test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others
digest: 06a6bf491207f77eef56833d368d2ecd041379a4453c5796200343e5eeb372a2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: e25cf6149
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

The engineering agents per workspace, slice 3g3-c (c1) of the project plan: the hard cap and the setup guide become a workspace's own, behind the projects seam.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py::test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others
```

## Break

In `lambda/jobs/workspace_delete/sweeps.py`, `'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_run_pk, 'ENGINEERING': engineering_settings_pk}` made `'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_run_pk}`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -883,7 +883,7 @@
 #: of the wrong shape): since 3g3-c also an engineering setting's (``ENGINEERING#engineering``,
 #: ``ENGINEERING#engineering_setup``, shared/engineering_settings_rows.py), with its history.
 _AGENT_REGISTRY_KINDS: Final[Mapping[str, Callable[[WorkspaceScope, str], str]]] = {
-    'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_run_pk, 'ENGINEERING': engineering_settings_pk}
+    'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_run_pk}
 
 
 def _agent_partitions(scope: WorkspaceScope, row: Mapping[str, Any]) -> list[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py:48: in test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others
E   assert not True
E    +  where True = any(<generator object test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others.<locals>.<genexpr> at 0xf95320e796c0>)
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py::test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others
========================= 1 failed, 1 warning in 2.55s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.46s =========================
```

## Reasons

A workspace's hard delete must take its engineering settings with it: the real `agents` owner-list sweep over moto's table deletes A's hard cap and setup partitions with their history and registry rows, and keeps another workspace's and the deployment's. The rows it expects are the ones the test wrote through the real save functions. Red on I6, where the sweep no longer reads the engineering registry kind and the settings outlive the workspace. (Re-judged at train 13's frozen 93eddc019, after its two landing fixes: the same break, red again here.)
- **Re-recorded** by voc-eval/248 on voc-lead's train 23 (at 05fd5383d) as 7.381.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.381.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.381.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
