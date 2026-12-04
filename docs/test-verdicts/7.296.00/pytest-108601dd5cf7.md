---
item: 7.296.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_criteria_are_extracted_from_the_workspaces_prd_and_saved_in_its_block
digest: 13deb85b8d809a54843ed75cea80ad0471974aa10812edf97a6e03a7366f4138
verdict: ACCEPT
evaluator: voc-eval/222
author: voc-mp-h/author
sha: 5ab4a9878
tree: 1b1d6f80e7f58a0fa0869cabc8b8083abe34a2af
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Validate step takes its workspace (3h-S3c, its last part on the projects; behind 7.294.00's projects' switch): in a workspace its block, PRDs, personas and documents are the workspace's (a PRD only another workspace holds answers as one that exists nowhere), its jobs run and save in the workspace, the caller's category scope is read against the workspace's categories and restricted sources, and a block naming a pin form is refused by name until the prototypes move (3h-S7).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_criteria_are_extracted_from_the_workspaces_prd_and_saved_in_its_block
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5ab4a9878, the carry's base.

## Break

The extracted criteria are saved to the deployment's project block, not the job's workspace's.

```diff
diff --git a/voc-datalake/lambda/shared/project_validation_routes.py b/voc-datalake/lambda/shared/project_validation_routes.py
--- a/voc-datalake/lambda/shared/project_validation_routes.py
+++ b/voc-datalake/lambda/shared/project_validation_routes.py
@@ -292,7 +292,7 @@
     prd = _row(table, project_id, f'PRD#{prd_id}', 'PRD not found', workspace=workspace)
     criteria = ai.extract_criteria(str(prd.get('content') or ''), language=config.get('response_language'))
     block = pv.update_block(table, project_id, lambda _stored: {'criteria': criteria, 'prd_document_id': prd_id},
-                            actor=config['actor'], reason=pv.REASON_CRITERIA_EXTRACTED, workspace=workspace)
+                            actor=config['actor'], reason=pv.REASON_CRITERIA_EXTRACTED, workspace=None)
     return {'validation': block}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:242: in test_criteria_are_extracted_from_the_workspaces_prd_and_saved_in_its_block
E   AssertionError: assert {'status': 'failed'} == {'status': 'completed'}
E     
E     Differing items:
E     {'status': 'failed'} != {'status': 'completed'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_criteria_are_extracted_from_the_workspaces_prd_and_saved_in_its_block
========================= 1 failed, 1 warning in 1.11s =========================
```

## Green

After `project_validation_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 1.03s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 1.13s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Criteria are extracted from the workspaces prd and saved in its block.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) and its assist worker (`assist_jobs.run` over `ASSIST_WORK`), with the real voice and Validate routes, stores and jobs, over the suite's moto world; the model calls and the relay's stop are the suite's stubs; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows and scopes are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (the extracted criteria are saved to the deployment's project block, not the job's workspace's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/222 on voc-lead's carry of voc-mp-h's 3h-S3c slices as 7.296.00 (tree 1b1d6f80, at 5ab4a9878), the first record of this test: the Break, Red and Green above are this run's.
