---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_refused_by_another_run_still_says_busy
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_refused_by_another_run_still_says_busy
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `return ConflictError(busy)` became `return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 5bde67894..1637c9254 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -487,7 +487,7 @@ def _run_refused(agent_id: str, busy: str) -> ConflictError:
     update_agent answers)."""
     if not _stored_agent(agent_id).get('owner_sub'):
         return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)
-    return ConflictError(busy)
+    return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)  # voc-eval3 break
 
 
 def _workspace_agent_fields(fields: Mapping[str, Any], context: WorkspaceContext | None,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ TestOwnerFirst.test_a_run_now_refused_by_another_run_still_says_busy _____
voc-datalake/lambda/api/test/test_agents_owner_codes.py:74: in test_a_run_now_refused_by_another_run_still_says_busy
    assert (status, body['error']) == (409, agents_handler.RUN_IN_PROGRESS)
E   AssertionError: assert (409, 'This a...e running it') == (409, 'This a... in progress')
E     
E     At index 1 diff: 'This agent has no owner to run as: turn it on (you become its owner) before running it' != 'This agent already has a run in progress'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_agents_owner_codes.py::TestOwnerFirst::test_a_run_now_refused_by_another_run_still_says_busy
========================= 2 failed, 6 passed in 1.60s ==========================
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

============================== 1 passed in 0.65s ===============================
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

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_codes.py .                [100%]

============================== 1 passed in 0.64s ===============================
```

## Reasons

`test_a_run_now_refused_by_another_run_still_says_busy`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
