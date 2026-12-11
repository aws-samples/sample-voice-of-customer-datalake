---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_a_members_start_is_their_workspaces_job_and_its_work_names_the_workspace[generate]
digest: a47574ed940931f7b69fa5d89504d125e6062bac8ddd8f18b335cd3fc1912b9e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Persona generation and research take their workspace (3h-S8, part 5b), with the seam on: the routes start a member's job in their workspace and name it in the work, check and read that workspace's feedback, refuse board requests there; the generator and the research steps read and write that workspace's keys only (the personas, their names to avoid, the replace and its audit, the report, the job status), make no avatars there yet, never read the boards, and ground on the deployment's memories only; NOT_YET is emptied for the slice.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_a_members_start_is_their_workspaces_job_and_its_work_names_the_workspace[generate]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

A project job's worker event names no workspace (its fields alone).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -869,7 +869,7 @@
     The seam with assistant plans: a plan's project-job wait reads the job row where this event puts it, so the wait
     follows the same seam (agents/plan_waits.py ``SEAM_KINDS``, agents/conductor/plan_decide.py);
     agents/test/test_plan_workspace_waits.py pins that the two move together."""
-    return workspace_payload(fields, _request_scope().context)
+    return dict(fields)
 
 
 def _started_assist(project_id: str, job_type: str, config: dict) -> Response:
```

## Red

```
_ test_a_members_start_is_their_workspaces_job_and_its_work_names_the_workspace[generate] _
<scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:168: in test_a_members_start_is_their_workspaces_job_and_its_work_names_the_workspace
    assert (handed.get('workspace_id'), handed['project_id'], handed['job_id']) == (WS_A, P_A, job_id)
E   AssertionError: assert (None, 'proj_...a7a74fbb4baa') == ('ws_01JC3Q8Z...a7a74fbb4baa')
E     
E     At index 0 diff: None != 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_a_members_start_is_their_workspaces_job_and_its_work_names_the_workspace[generate]
============================== 1 failed in 1.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py::test_a_members_start_is_their_workspaces_job_and_its_work_names_the_workspace[generate]
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

## Reasons

- **Tests the item.** A members start is their workspaces job and its work names the workspace.
- **Real path.** The real routes (projects_handler's resolver), the real generator (`projects.generate_personas` through its job) and the real research steps, over the moto world of the workspace suites (two workspaces and the deployment, each with its own rows); only Bedrock, the image model and the state machine are the suites' stand-ins.
- **Not a tautology.** The expected keys, rows and answers are the test's literals over its own two workspaces and deployment, not values computed.
- **Fails on the break.** With the break (a project job's worker event names no workspace (its fields alone)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.237.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
