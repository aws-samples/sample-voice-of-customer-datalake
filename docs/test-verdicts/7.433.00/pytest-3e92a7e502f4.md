---
item: 7.433.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_agents_runs_are_swept_by_the_agents_sweep
digest: 99d2f9e6ccfc7e5cfa10d5c6bfa60d9b6710b8d6b8ae324e6ce4cf4483e1e3a4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r1, the agents' runs copied into default (the Mac's 19:43: M1's precondition 2 refused on them).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_agents_runs_are_swept_by_the_agents_sweep
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/sweeps.py`, `'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_run_pk, 'ENGINEERING': engineering_settings_pk}` became `'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_pk, 'ENGINEERING': engineering_settings_pk}  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
index 85dd7b135..4e8b95e6c 100644
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -777,7 +777,7 @@ def _per_sub(partition_of: Callable[[str, WorkspaceScope], str]) -> Callable[[Wo
 #: of the wrong shape): since 3g3-c also an engineering setting's (``ENGINEERING#engineering``,
 #: ``ENGINEERING#engineering_setup``, shared/engineering_settings_rows.py), with its history.
 _AGENT_REGISTRY_KINDS: Final[Mapping[str, Callable[[WorkspaceScope, str], str]]] = {
-    'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_run_pk, 'ENGINEERING': engineering_settings_pk}
+    'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_pk, 'ENGINEERING': engineering_settings_pk}  # voc-eval3 break
 
 
 def _agent_partitions(scope: WorkspaceScope, row: Mapping[str, Any]) -> list[str]:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______________ test_the_agents_runs_are_swept_by_the_agents_sweep ______________
voc-datalake/lambda/shared/test/test_migrate_default_script.py:1958: in test_the_agents_runs_are_swept_by_the_agents_sweep
    assert sweeps._agent_partitions(scope, {'sk': f'RUN#{run}'}) == [f'WS#{WS}#RUN#{run}']
E   AssertionError: assert [] == ['WS#ws_01JC3...456789abcdef']
E     
E     Right contains one more item: 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RUN#ar_0123456789abcdef'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_agents_runs_are_swept_by_the_agents_sweep
======================== 1 failed, 314 passed in 4.47s =========================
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

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.37s ===============================
```

## Reasons

``SWEPT_AS``' ``agent_runs`` (3g3-r1), held by code: a run's journal (``agent_run_pk``) and its own row, in its agent's partition (``agent_pk``), are partitions the delete's registry places under ``agents``, and the agents sweep builds a journal's partition from the run's ``RUN#{run}`` registry row (sweeps.py ``_AGENT_REGISTRY_KINDS``), so default's delete reaches each run the copy registers. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
