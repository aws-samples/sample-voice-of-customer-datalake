---
item: 7.467.01
test: voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py::test_a_second_engineering_run_now_is_refused_as_busy
digest: 7755f80dcde10c77704dd5a9d0322ab6504ca26a160e51ef1bf69314c6c22467
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py::test_a_second_engineering_run_now_is_refused_as_busy
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/lambda/api/agents_handler.py`, `return ConflictError(busy)` became `return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 71ebe1e65..d1dcfdea4 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -558,7 +558,7 @@
     update_agent answers), in the run's scope (3g3-r2a)."""
     if not _stored_agent(agent_id, context=context).get('owner_sub'):
         return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)
-    return ConflictError(busy)
+    return ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)  # voc-eval3 break
 
 
 def _workspace_agent_fields(fields: Mapping[str, Any], context: WorkspaceContext | None,
```

## Red

```
_____________ test_a_second_engineering_run_now_is_refused_as_busy _____________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py:26: in test_a_second_engineering_run_now_is_refused_as_busy
    assert (status, body['error']) == (409, agents_handler.RUN_IN_PROGRESS)
E   AssertionError: assert (409, 'This a...e running it') == (409, 'This a... in progress')
E     
E     At index 1 diff: 'This agent has no owner to run as: turn it on (you become its owner) before running it' != 'This agent already has a run in progress'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py::test_a_second_engineering_run_now_is_refused_as_busy
============================== 1 failed in 0.86s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_owner_codes.py::test_a_second_engineering_run_now_is_refused_as_busy
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

`test_a_second_engineering_run_now_is_refused_as_busy`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a3204a8a at f2bcc5d58 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 12:09 split of train 61's records.
