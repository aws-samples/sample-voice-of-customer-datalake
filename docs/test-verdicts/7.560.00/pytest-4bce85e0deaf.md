---
item: 7.560.00
test: voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[POST-feature-requests]
digest: 336b5249070b537f1b97586cff153f3834f0e17eb09cc3b769ab878b64fde1f3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' follow-ups after F3 (a): the cut-over freeze lets a workspace file, and nine tests rewritten.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[POST-feature-requests]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 48's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6e6183324.

## Break

A new request is the deployment's write again even with a header, as before the fix: under the freeze another workspace's filing is refused.

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze_routes.py b/voc-datalake/lambda/shared/deployment_freeze_routes.py
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -232,7 +232,7 @@
         'POST /participants/asks/<ask_id>/cancel', 'DELETE /participants/asks/<ask_id>',
     })),
     'feature_requests_routes.py': (_DEPLOYMENTS_REQUESTS, frozenset({
-        'POST /feature-requests/<request_id>/promote',
+        'POST /feature-requests', 'POST /feature-requests/<request_id>/promote',
     })),
     'users_handler.py': (
         ("the deployment's people (the member pass copies their groups, accounts and attributes): a new user, an "
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py F    [100%]
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py:143: in test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope
E   assert 503 == 404
FAILED voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[POST-feature-requests]
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `deployment_freeze_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Under the freeze in another workspace each goes on to its scope.
- **Real path.** The real engagement handler runs its route through the API's freeze check (shared/deployment_freeze.py, deployment_freeze_routes.py) over moto's tables, the freeze row written in the deployment's table as M3's cut-over writes it; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a new request is the deployment's write again even with a header, as before the fix: under the freeze another workspace's filing is refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 48 as 7.560.00 (at 6e6183324, tree 789524e2), the first record of this test. The Break, Red and Green above are this run's.
