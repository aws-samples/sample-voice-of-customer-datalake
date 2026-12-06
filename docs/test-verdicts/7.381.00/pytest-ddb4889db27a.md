---
item: 7.381.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py::test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others
digest: c56176dbe35adafca3867d8c0d6bf32340564bb4d6a0ef0ec2bc5c8942f8d263
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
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
index fffd36d95..ce61d2e70 100644
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -760,7 +760,7 @@ def _per_sub(partition_of: Callable[[str, WorkspaceScope], str]) -> Callable[[Wo
 #: of the wrong shape): since 3g3-c also an engineering setting's (``ENGINEERING#engineering``,
 #: ``ENGINEERING#engineering_setup``, shared/engineering_settings_rows.py), with its history.
 _AGENT_REGISTRY_KINDS: Final[Mapping[str, Callable[[WorkspaceScope, str], str]]] = {
-    'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_run_pk, 'ENGINEERING': engineering_settings_pk}
+    'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_run_pk}
 
 
 def _agent_partitions(scope: WorkspaceScope, row: Mapping[str, Any]) -> list[str]:
```

## Red

The test file run on this break; this test's section, red at its own assertion:

```
_ test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others _
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py:48: in test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others
    assert not any(str(row['pk']).startswith(f'WS#{WS}#') for row in world.agents.scan()['Items'])
E   assert not True
E    +  where True = any(<generator object test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others.<locals>.<genexpr> at 0xe6edc685e4d0>)

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py::test_the_agents_sweep_deletes_the_workspaces_engineering_settings_and_keeps_the_others
======================== 1 failed, 73 passed in 10.70s =========================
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

voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py . [100%]

============================== 1 passed in 2.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py . [100%]

============================== 1 passed in 2.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_settings_sweep.py . [100%]

============================== 1 passed in 2.77s ===============================
```

## Reasons

A workspace's hard delete must take its engineering settings with it: the real `agents` owner-list sweep over moto's table deletes A's hard cap and setup partitions with their history and registry rows, and keeps another workspace's and the deployment's. The rows it expects are the ones the test wrote through the real save functions. Red on I6, where the sweep no longer reads the engineering registry kind and the settings outlive the workspace. (Re-judged at train 13's frozen 93eddc019, after its two landing fixes: the same break, red again here.)
