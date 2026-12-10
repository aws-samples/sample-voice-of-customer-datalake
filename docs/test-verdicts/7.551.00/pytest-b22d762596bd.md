---
item: 7.551.00
test: voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[PUT-feature-requests-boards-board_ref]
digest: d4588007f89d64801ee653fe94f9c00dce5006c55b2e42128f9259724182247b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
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

a board's edit, which acts in the request's workspace, is put in the deployment-wide table and refused in any workspace

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze_routes.py b/voc-datalake/lambda/shared/deployment_freeze_routes.py
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -233,7 +233,7 @@
     })),
     'feature_requests_routes.py': (_DEPLOYMENTS_REQUESTS, frozenset({
         'POST /feature-requests', 'POST /feature-requests/<request_id>/promote',
-        'POST /feature-requests/<request_id>/supports',
+        'POST /feature-requests/<request_id>/supports', 'PUT /feature-requests/boards/<board_ref>',  # voc-eval break
     })),
     'users_handler.py': (
         ("the deployment's people (the member pass copies their groups, accounts and attributes): a new user, an "
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py F    [100%]
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py:138: in test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope
E   assert 503 == 404
FAILED voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[PUT-feature-requests-boards-board_ref]
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `deployment_freeze_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Under the freeze in another workspace each goes on to its scope.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a board's edit, which acts in the request's workspace, is put in the deployment-wide table and refused in any workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
