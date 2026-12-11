---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_researchs_methodology_reads_the_workspaces_project
digest: 623e728166fe2efef22343ccb93f527cf8b74138a3011c8ba144285153dd7375
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_researchs_methodology_reads_the_workspaces_project
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c234f26e2, the carry's base.

## Break

projects_handler: `assessment = methodology.assess('research', _methodology_items(project_id, workspace=works` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1292,7 +1292,7 @@
     _refuse_board_requests_in_a_workspace(research_config, workspace=workspace)
     # The methodology is read before anything starts: a failed read is a 500 with no job and no paid run.
     # Research reads personas only when some are selected: say so when it runs without.
-    assessment = methodology.assess('research', _methodology_items(project_id, workspace=workspace),
+    assessment = methodology.assess('research', _methodology_items(project_id, workspace=None),
                                     used={'personas': bool(research_config['selected_persona_ids'])})
     # 400 before any job row or execution when nothing matches (F1). Only on the
     # Step Functions path: the fallback (run_research) makes its own check.
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py F    [100%]
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py:58: in test_researchs_methodology_reads_the_workspaces_project
E   AssertionError: assert [{'step': 'pe...': 'missing'}] == [{'step': 'pe...ot_selected'}]
E     
E     At index 0 diff: {'step': 'personas', 'reason': 'missing'} != {'step': 'personas', 'reason': 'not_selected'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_researchs_methodology_reads_the_workspaces_project
========================= 1 failed, 1 warning in 1.02s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py .    [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py .    [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py .    [100%]
========================= 1 passed, 1 warning in 1.13s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Researchs methodology reads the workspaces project.
- **Real path.** The real handlers (`api/projects_handler.py`, `api/projects.py`, `research/research_step_handler.py`) over the suites' moto worlds and patched job-status writes; nothing of the workspace scope under test mocked.
- **Not a tautology.** The expected scope, refusal and rows are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (projects_handler: `assessment = methodology.assess('research', _methodology_items(project_id, workspace=works` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/160 on voc-lead's carry of voc-mp-e's 18dc6d8cb as 7.249.00 (tree 401c4335, at c234f26e2), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.237.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
