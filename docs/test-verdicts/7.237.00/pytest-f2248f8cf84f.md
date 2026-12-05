---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_researchs_no_feedback_check_reads_the_workspaces_feedback
digest: 8481b4eb7e85d86e8286a3adfb8515bbf90680bbf4b988dfa8875550767599d5
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-e/author
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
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
@@ -1283,7 +1283,7 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py F    [100%]
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py:44: in test_researchs_no_feedback_check_reads_the_workspaces_feedback
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/contextlib.py:210: in __exit__
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:107: in _nothing_starts
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/contextlib.py:210: in __exit__
voc-datalake/lambda/api/test/workspace_route_cases.py:46: in nothing_changes
E   AssertionError
FAILED voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_researchs_no_feedback_check_reads_the_workspaces_feedback
========================= 1 failed, 1 warning in 0.97s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py .    [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py .    [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py .    [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Researchs no feedback check reads the workspaces feedback.
- **Real path.** The real handlers (`api/projects_handler.py`, `api/projects.py`, `research/research_step_handler.py`) over the suites' moto worlds and patched job-status writes; nothing of the workspace scope under test mocked.
- **Not a tautology.** The expected scope, refusal and rows are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (projects_handler: `precheck=(lambda: ensure_research_feedback(research_config, workspace=workspace)) if state` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/160 on voc-lead's carry of voc-mp-e's 18dc6d8cb as 7.249.00 (tree 401c4335, at c234f26e2), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
