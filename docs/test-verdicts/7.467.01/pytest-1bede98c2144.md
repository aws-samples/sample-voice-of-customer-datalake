---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerMoved::test_an_agent_archived_meanwhile_is_404_not_owner_moved
digest: fee76b4b8a5dd8f32a945f4ebb75ce743425837d2df5840b13eca02287890edf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The heartbeat skips an agent that is on with no owner, named, instead of reading its trigger again every tick; the owner refusals carry codes and say which race they lost (7.462.00's follow-up).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerMoved::test_an_agent_archived_meanwhile_is_404_not_owner_moved
```

## Break

In `voc-datalake/lambda/shared/agents_store.py`, `return found is not None and (allow_archived or found.get('status') != AGENT_STATUS_ARCHIVED)` became `return True  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index ead471826..2a9bc705e 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -848,7 +848,7 @@ def _still_there(table: Any, agent_id: str, workspace: WorkspaceScope | None, al
     """Whether an agent whose conditioned update failed still exists (and, unless ``allow_archived``, is not archived),
     read strongly consistent (``get_agent``): then its owner moved (409), else it is gone (404, as before 7.462.00)."""
     found = get_agent(table, agent_id, workspace=workspace)
-    return found is not None and (allow_archived or found.get('status') != AGENT_STATUS_ARCHIVED)
+    return True  # voc-eval3 break
 
 
 def set_agent_attributes(table: Any, agent_id: str, fields: Mapping[str, Any]) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ TestOwnerMoved.test_an_agent_archived_meanwhile_is_404_not_owner_moved ____
voc-datalake/lambda/api/test/test_agents_owner_codes.py:99: in test_an_agent_archived_meanwhile_is_404_not_owner_moved
    assert status == 404
E   assert 409 == 404

FAILED voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerMoved::test_an_agent_archived_meanwhile_is_404_not_owner_moved
========================= 1 failed, 5 passed in 1.14s ==========================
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

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.65s ===============================
```

## Reasons

`test_an_agent_archived_meanwhile_is_404_not_owner_moved`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
