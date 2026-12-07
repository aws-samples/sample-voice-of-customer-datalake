---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_default_s_hard_delete_reaches_every_copied_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_default_s_hard_delete_reaches_every_copied_row
```

## Break

In `voc-datalake/scripts/workspaces/migration_copy.py`, `if pk.startswith(head) and shape.fullmatch(row_id):` became `if False:  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index e55e6c537..343d26541 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -481,7 +481,7 @@ def _agents_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any]
     pk = str(item['pk'])
     for head, shape, id_field in AGENT_REGISTRY_HEADS:
         row_id = pk.removeprefix(head)
-        if pk.startswith(head) and shape.fullmatch(row_id):
+        if False:  # voc-eval3 break
             key = {'pk': agent_registry_pk(WorkspaceScope(ws)), 'sk': pk}
             return {**_listing_row(key, item, at), id_field: row_id, 'created_at': at}
     return None
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____________ test_default_s_hard_delete_reaches_every_copied_row ______________
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:158: in test_default_s_hard_delete_reaches_every_copied_row
    assert {pk for pk, _sk in _copies(deployment)} <= reached
E   AssertionError: assert {'WS#ws_01M98...0123456789ab'} <= {'WS#ws_01M98...ENT_REGISTRY'}
E     
E     Extra items in the left set:
E     'WS#ws_01M9860DGRH4ZKYG8VCZX99FYY#WORKFLOW#wf_0123456789ab'
E     'WS#ws_01M9860DGRH4ZKYG8VCZX99FYY#AGENT#ag_0123456789ab'
E     'WS#ws_01M9860DGRH4ZKYG8VCZX99FYY#AGENT#ag_0123456789ac'

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_default_s_hard_delete_reaches_every_copied_row
======================== 2 failed, 451 passed in 22.58s ========================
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

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.83s ===============================
```

## Reasons

jobs/workspace_delete/sweeps.py: the agents' owner list reads ``WS#{d}#AGENT_REGISTRY`` and deletes each partition it names whole, then the registry: every copy is in one of them. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
