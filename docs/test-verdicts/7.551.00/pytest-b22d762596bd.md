---
item: 7.551.00
test: voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[PUT-feature-requests-boards-board_ref]
digest: 371838f0e0e164ce6f978a17c58ce5935b4e2bf5cd3eb526ff6506c9bc527cd7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[PUT-feature-requests-boards-board_ref]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

A board's edit, which acts in the request's workspace, is put in the deployment-wide table and refused in any workspace.

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze_routes.py b/voc-datalake/lambda/shared/deployment_freeze_routes.py
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -251,7 +251,7 @@
         'POST /participants/asks/<ask_id>/cancel', 'DELETE /participants/asks/<ask_id>',
     })),
     'feature_requests_routes.py': (_DEPLOYMENTS_REQUESTS, frozenset({
-        'POST /feature-requests/<request_id>/promote',
+        'POST /feature-requests/<request_id>/promote', 'PUT /feature-requests/boards/<board_ref>',  # voc-eval break
     })),
     'users_handler.py': (
         ("the deployment's people (the member pass copies their groups, accounts and attributes): a new user, an "
```

## Red

```
_ test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[PUT-feature-requests-boards-board_ref] _
<scratch>/voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py:143: in test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope
    assert status == 404
E   assert 503 == 404
FAILED <scratch>/voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[PUT-feature-requests-boards-board_ref]
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[PUT-feature-requests-boards-board_ref]
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

## Reasons

- **Tests the item.** Under the freeze in another workspace each goes on to its scope.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a board's edit, which acts in the request's workspace, is put in the deployment-wide table and refused in any workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.551.00: 7.560.00 (75e92aa4a, the freeze fix and the REJECT rewrites) edited this test's file (test_freeze_workspace_scoped_routes.py), which moved its digest. The Break is the earlier verdict's own rule, refitted to the list 7.560.00 shortened (the board's edit added beside Promote, the one route left there), applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 2ed38228 at 724b6aa1f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00, taken for voc-eval/248 (voc-eval's 21:53 note, which left 7.566.00's moved entries to voc-eval2): a later carry edited this test's file or its chain, which moved its digest.
