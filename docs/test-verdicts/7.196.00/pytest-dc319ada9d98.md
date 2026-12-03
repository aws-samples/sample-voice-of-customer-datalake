---
item: 7.196.00
test: voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise
digest: 5ffbb8d945764ee527fce1cad79e8a58265064e142520fda6bbe61a18c40b8ff
verdict: ACCEPT
evaluator: voc-eval/145
author: voc-mp-d/author
sha: cf863f02f
tree: 9f0816e9a3b3ec1f07bdce707763b8e956897b28
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's two assists take their workspace (3h-S8 part 3), behind the projects seam: with `RESOLVE` on, a member's persona review asks their workspace's personas (or its company library) and files its comments in the document's series there, and "Revise from comments" reads that workspace's threads and evidence and writes its version and marks there; a proposal's save reads its pass in the same workspace. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

A proposal's save looks its pass up in the deployment's job partition whatever the request's scope.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1531,7 +1531,7 @@
     workspace = _request_scope().workspace
     _require_autonomous_edit_allowed(project_id, document_id, workspace)
     proposal = None if revise_job_id is None else document_revision.ProposalSave(
-        job_id=revise_job_id, job=_project_job_row(project_id, revise_job_id, workspace=workspace),
+        job_id=revise_job_id, job=_project_job_row(project_id, revise_job_id, workspace=None),
         caller_sub=_request_caller().subject, actor=actor_from_event(app.current_event.raw_event))
     return update_document(project_id, document_id, body, proposal=proposal, workspace=workspace)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_document_assists_workspace.py:284: in test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise
E   AssertionError: {'success': False, 'error': 'That revision was not found in this project', 'code': 'revise_refused'}
E   assert 400 == 200
FAILED voc-datalake/lambda/api/test/test_document_assists_workspace.py::test_a_proposal_pass_saved_in_its_workspace_is_recorded_as_that_revise
========================= 1 failed, 1 warning in 1.14s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.13s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_document_assists_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.11s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An AI-assisted pass in A proposes; saving the proposal through the document's edit in A must record the new version as that pass's revise.
- **Real path.** The projects API runs end to end through the seam, the workspace resolver and the project gate over moto tables (the store edge), each scope with its own document, series, personas and feedback; the worker's run and the model calls are driven or recorded by the suite. `RESOLVE` is turned on by the fixture, as the flip will.
- **Not a tautology.** The expected statuses, keys and texts are literals of the test or rows read back from the tables, not values the code under test computed.
- **Fails on the break.** With the pass looked up in the deployment's partition, it is not found and the save is refused (line 284).
- **Stable.** Green 3/3 after the restore (and its file, 22 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/45 after the author reshaped this suite for pyright and jscpd (its own world dataclass, the fixture's patches in a loop, five cases reworded with the same checks), so the digest moved: the Break is the same, and the Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
