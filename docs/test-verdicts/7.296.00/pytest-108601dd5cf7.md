---
item: 7.296.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_criteria_are_extracted_from_the_workspaces_prd_and_saved_in_its_block
digest: 959b664ddb13016734d9ab7490586ca1e47f754d8db576568fbf1fbfba38ad58
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h/author
sha: e25cf6149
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
@@ -285,7 +285,7 @@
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
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:351: in test_criteria_are_extracted_from_the_workspaces_prd_and_saved_in_its_block
E   AssertionError: assert {'status': 'failed'} == {'status': 'completed'}
E     
E     Differing items:
E     {'status': 'failed'} != {'status': 'completed'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_criteria_are_extracted_from_the_workspaces_prd_and_saved_in_its_block
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `project_validation_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

## Reasons

- **Tests the item.** Criteria are extracted from the workspaces prd and saved in its block.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) and its assist worker (`assist_jobs.run` over `ASSIST_WORK`), with the real voice and Validate routes, stores and jobs, over the suite's moto world; the model calls and the relay's stop are the suite's stubs; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows and scopes are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (the extracted criteria are saved to the deployment's project block, not the job's workspace's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/222 on voc-lead's carry of voc-mp-h's 3h-S3c slices as 7.296.00 (tree 1b1d6f80, at 5ab4a9878), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 7074298d, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 65319a22, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.296.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.296.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
