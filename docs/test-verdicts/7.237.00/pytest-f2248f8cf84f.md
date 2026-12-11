---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_researchs_no_feedback_check_reads_the_workspaces_feedback
digest: 623e728166fe2efef22343ccb93f527cf8b74138a3011c8ba144285153dd7375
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

Persona generation and research take their workspace: in a workspace, research refuses a request for the board's requests, its no-feedback check reads the workspace's feedback and its methodology the workspace's project; a persona save checks the workspace's project and adding keeps the workspace's personas; every research step, the error step too, records its progress on the workspace's job row.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_researchs_no_feedback_check_reads_the_workspaces_feedback
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c234f26e2, the carry's base.

## Break

projects_handler: `precheck=(lambda: ensure_research_feedback(research_config, workspace=workspace)) if state` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1298,7 +1298,7 @@
     # Step Functions path: the fallback (run_research) makes its own check.
     job_id = _started_job(
         project_id, 'research', 'research_config', research_config, status='pending',
-        precheck=(lambda: ensure_research_feedback(research_config, workspace=workspace)) if state_machine_arn
+        precheck=(lambda: ensure_research_feedback(research_config, workspace=None)) if state_machine_arn
         else None,
     )
 
```

## Red

```
________ test_researchs_no_feedback_check_reads_the_workspaces_feedback ________
<scratch>/voc-datalake/lambda/api/test/test_research_route_rules_workspace.py:44: in test_researchs_no_feedback_check_reads_the_workspaces_feedback
    with _nothing_starts(world, machine):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<home>/<python>/lib/python3.15/contextlib.py:210: in __exit__
    next(self.gen)
<scratch>/voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:107: in _nothing_starts
    with nothing_changes(world):
         ^^^^^^^^^^^^^^^^^^^^^^
<home>/<python>/lib/python3.15/contextlib.py:210: in __exit__
    next(self.gen)
<scratch>/voc-datalake/lambda/api/test/workspace_route_cases.py:46: in nothing_changes
    assert world.all_rows() == before
           ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError
FAILED <scratch>/voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_researchs_no_feedback_check_reads_the_workspaces_feedback
============================== 1 failed in 0.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_researchs_no_feedback_check_reads_the_workspaces_feedback
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

## Reasons

- **Tests the item.** Researchs no feedback check reads the workspaces feedback.
- **Real path.** The real handlers (`api/projects_handler.py`, `api/projects.py`, `research/research_step_handler.py`) over the suites' moto worlds and patched job-status writes; nothing of the workspace scope under test mocked.
- **Not a tautology.** The expected scope, refusal and rows are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (projects_handler: `precheck=(lambda: ensure_research_feedback(research_config, workspace=workspace)) if state` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/160 on voc-lead's carry of voc-mp-e's 18dc6d8cb as 7.249.00 (tree 401c4335, at c234f26e2), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.237.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
