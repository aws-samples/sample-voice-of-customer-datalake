---
item: 7.381.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py::test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others
digest: 5af821d67d3bfc126e3e7d800e9d718b95395aed76b0c0c3d35d53a744236eb8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: 05fd5383d
tree: 181c6eb72e995746c3e6d1735650c2fca087fb2f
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
@@ -777,7 +777,7 @@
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
E    +  where True = any(<generator object test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others.<locals>.<genexpr> at 0xe7cece81f6a0>)
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py::test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others
========================= 1 failed, 1 warning in 2.59s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A workspace's hard delete must take its engineering settings with it: the real `agents` owner-list sweep over moto's table deletes A's hard cap and setup partitions with their history and registry rows, and keeps another workspace's and the deployment's. The rows it expects are the ones the test wrote through the real save functions. Red on I6, where the sweep no longer reads the engineering registry kind and the settings outlive the workspace. (Re-judged at train 13's frozen 93eddc019, after its two landing fixes: the same break, red again here.)
- **Re-recorded** by voc-eval/248 on voc-lead's train 23 (at 05fd5383d) as 7.381.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
