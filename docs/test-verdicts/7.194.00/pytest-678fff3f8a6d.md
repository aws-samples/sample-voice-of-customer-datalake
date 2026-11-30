---
item: 7.194.00
test: voc-datalake/lambda/agents/test/test_plan_workspace_waits.py::test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job
digest: 1e86932c32fbb4b1fbf0a4b65bc055d478d6d301b1df6bb693b989539addb0d4
verdict: ACCEPT
evaluator: voc-eval/30
author: voc-mp-d/author
sha: 6f8c7adfb
tree: 26ea026fdfb67be834328a5633154dc10c6a2259
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's jobs and the Product tab's extract take their workspace (3h-S8, part 1), behind the projects seam: with `RESOLVE` on, a member's job list and a job's status read their workspace's rows, the extract starts its document-generator job there (its row, lock and counters the workspace's, its event naming the workspace), the worker runs the extract in the event's workspace and still refuses every other work of a workspace's job, and a workspace plan's project-job wait reads its workspace's job. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_workspace_waits.py::test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to
voc-mp-i's working tree (the change unstaged on 7f90e1e6e; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

`_wait_workspace` no longer lets a project job's wait follow the seam (`SEAM_KINDS` dropped).

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_decide.py b/voc-datalake/lambda/agents/conductor/plan_decide.py
--- a/voc-datalake/lambda/agents/conductor/plan_decide.py
+++ b/voc-datalake/lambda/agents/conductor/plan_decide.py
@@ -72,8 +72,7 @@
     (shared/ws_repo.py ``scope_from_message``) when the META's field names no workspace: never read deployment-wide
     instead."""
     kind = wait.get('for')
-    in_workspace = kind in plan_waits.WORKSPACE_KINDS or (kind in plan_waits.SEAM_KINDS
-                                                          and project_request_scope.RESOLVE)
+    in_workspace = kind in plan_waits.WORKSPACE_KINDS
     if not in_workspace or WORKSPACE_FIELD not in state.meta:
         return None
     return scope_from_message(state.meta)
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_workspace_waits.py F           [100%]
voc-datalake/lambda/agents/test/test_plan_workspace_waits.py:211: in test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job
E   AssertionError: assert None == WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +  where None = <function _wait_workspace at 0xfa8bc0a9a560>(PlanState(meta={'plan_id': 'plan_1', 'status': 'running', 'approver_sub': 'sub-ada', 'approver_username': 'ada', 'work..._1', 'job_id': 'job_7'}}}, order=['s0', 's1'], now=datetime.datetime(2026, 11, 14, 9, 0, tzinfo=datetime.timezone.utc)), {'for': 'project_job', 'project_id': 'proj_1', 'job_id': 'job_7'})
E    +    where <function _wait_workspace at 0xfa8bc0a9a560> = plan_decide._wait_workspace
E    +    and   PlanState(meta={'plan_id': 'plan_1', 'status': 'running', 'approver_sub': 'sub-ada', 'approver_username': 'ada', 'work..._1', 'job_id': 'job_7'}}}, order=['s0', 's1'], now=datetime.datetime(2026, 11, 14, 9, 0, tzinfo=datetime.timezone.utc)) = _state({'for': 'project_job', 'project_id': 'proj_1', 'job_id': 'job_7'}, **{'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
E    +  and   WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED voc-datalake/lambda/agents/test/test_plan_workspace_waits.py::test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job
========================= 1 failed, 1 warning in 0.19s =========================
```

## Green

After `plan_decide.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_workspace_waits.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_workspace_waits.py .           [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_workspace_waits.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With the seam on, a workspace plan's project-job wait must be read in the plan's workspace (a deployment plan's in none). Broken (project jobs no longer follow the seam), the wait is the deployment's.
- **Real path.** The conductor's real `_wait_workspace` over a plan state; the seam's `RESOLVE` set as the flip will.
- **Not a tautology.** The expected values are literals of the test or rows read back from the tables, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and its five files, 87 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
