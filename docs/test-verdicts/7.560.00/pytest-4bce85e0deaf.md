---
item: 7.560.00
test: voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_another_workspace_each_goes_on_to_its_scope[POST-feature-requests]
digest: 0e7a67d31edaaa609d69312031e200bb164e5b6e2c9c1d8276889c0fff715d7c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
@@ -252,7 +252,7 @@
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
========================= 1 failed, 1 warning in 0.62s =========================
```

## Green

After `deployment_freeze_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.59s =========================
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
- **Judged again** by voc-eval2/1 on tree 2ed38228 at 724b6aa1f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 51 (at 724b6aa1f) as 7.560.00, taken for voc-eval/248 (voc-eval's 21:53 note, which left 7.566.00's moved entries to voc-eval2): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
