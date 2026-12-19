---
item: 7.194.00
test: voc-datalake/lambda/agents/test/test_plan_workspace_waits.py::test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job
digest: 4a56b374f25e0544d11527f0f7ed436a1a4f1afede15c5bc57003a3b8b50d48c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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

A project's jobs and the Product tab's extract take their workspace (3h-S8, part 1), behind the projects seam: with `RESOLVE` on, a member's job list and a job's status read their workspace's rows, the extract starts its document-generator job there (its row, lock and counters the workspace's, its event naming the workspace), the worker runs the extract in the event's workspace and still refuses every other work of a workspace's job, and a workspace plan's project-job wait reads its workspace's job. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_workspace_waits.py::test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to
voc-mp-i's working tree (the change unstaged on 7f90e1e6e; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

`_wait_workspace` no longer lets a project job's wait follow the seam (`SEAM_KINDS` dropped). (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/agents/conductor/plan_decide.py
+++ b/voc-datalake/lambda/agents/conductor/plan_decide.py
@@ -75,5 +75,4 @@
     (shared/ws_repo.py ``scope_from_message``) when the META's field names no workspace: never read deployment-wide
     instead."""
     kind = wait.get('for')
-    in_workspace = kind in plan_waits.WORKSPACE_KINDS or (kind in plan_waits.SEAM_KINDS
-                                                          and project_request_scope.RESOLVE)
+    in_workspace = kind in plan_waits.WORKSPACE_KINDS
```

## Red

```
_ test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job _
<scratch>/voc-datalake/lambda/agents/test/test_plan_workspace_waits.py:211: in test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job
    assert plan_decide._wait_workspace(_state(JOB_WAIT, **{WORKSPACE_FIELD: WS}), JOB_WAIT) == WorkspaceScope(WS)
E   AssertionError: assert None == WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E    +  where None = <function _wait_workspace at 0xf5d23d0d2820>(PlanState(meta={'plan_id': 'plan_1', 'status': 'running', 'approver_sub': 'sub-ada', 'approver_username': 'ada', 'work..._1', 'job_id': 'job_7'}}}, order=['s0', 's1'], now=datetime.datetime(2026, 11, 14, 9, 0, tzinfo=datetime.timezone.utc)), {'for': 'project_job', 'project_id': 'proj_1', 'job_id': 'job_7'})
E    +    where <function _wait_workspace at 0xf5d23d0d2820> = plan_decide._wait_workspace
E    +    and   PlanState(meta={'plan_id': 'plan_1', 'status': 'running', 'approver_sub': 'sub-ada', 'approver_username': 'ada', 'work..._1', 'job_id': 'job_7'}}}, order=['s0', 's1'], now=datetime.datetime(2026, 11, 14, 9, 0, tzinfo=datetime.timezone.utc)) = _state({'for': 'project_job', 'project_id': 'proj_1', 'job_id': 'job_7'}, **{'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
E    +  and   WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8') = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED <scratch>/voc-datalake/lambda/agents/test/test_plan_workspace_waits.py::test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job
============================== 1 failed in 0.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/test/test_plan_workspace_waits.py::test_with_the_seam_on_a_workspace_plans_project_job_wait_reads_its_workspaces_job
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

- **Tests the item.** With the seam on, a workspace plan's project-job wait must be read in the plan's workspace (a deployment plan's in none). Broken (project jobs no longer follow the seam), the wait is the deployment's.
- **Real path.** The conductor's real `_wait_workspace` over a plan state; the seam's `RESOLVE` set as the flip will.
- **Not a tautology.** The expected values are literals of the test or rows read back from the tables, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and its five files, 87 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.194.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
