---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_erasure_workspace_routes.py::TestStartingAnErasureInAWorkspace::test_a_whole_source_erasure_in_a_workspace_is_its_own_job_under_its_own_lock
digest: 0d702bb69d005477e90e3350ed3cdf200a9c3a542a97b7930b3f15cc4108e653
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_erasure_workspace_routes.py::TestStartingAnErasureInAWorkspace::test_a_whole_source_erasure_in_a_workspace_is_its_own_job_under_its_own_lock
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

Another workspace's whole source refused at the route (my pre-judge's break td382 w1). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/erasure_scope.py
+++ b/voc-datalake/lambda/shared/erasure_scope.py
@@ -125,2 +125,2 @@
-    if context is None or context.slug != DEFAULT_WORKSPACE_SLUG:
-        return True
+    if context is None:
+        return True
```

## Red

```
_ TestStartingAnErasureInAWorkspace.test_a_whole_source_erasure_in_a_workspace_is_its_own_job_under_its_own_lock _
<scratch>/voc-datalake/lambda/api/test/test_erasure_workspace_routes.py:208: in test_a_whole_source_erasure_in_a_workspace_is_its_own_job_under_its_own_lock
    assert status == 202, answer
E   AssertionError: {'success': False, 'error': "An erasure in this workspace is by author, source_id, csv_row_id or email: a whole-source erasure is the deployment's here. Send it without X-Workspace-Id as a deployment admin."}
E   assert 400 == 202
FAILED <scratch>/voc-datalake/lambda/api/test/test_erasure_workspace_routes.py::TestStartingAnErasureInAWorkspace::test_a_whole_source_erasure_in_a_workspace_is_its_own_job_under_its_own_lock
============================== 1 failed in 2.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_erasure_workspace_routes.py::TestStartingAnErasureInAWorkspace::test_a_whole_source_erasure_in_a_workspace_is_its_own_job_under_its_own_lock
============================== 1 passed in 2.05s ===============================
```

```
============================== 1 passed in 2.06s ===============================
```

```
============================== 1 passed in 2.08s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (another workspace's whole source refused at the route (my pre-judge's break td382 w1)).
- **real_path**: it drives the product's own code (erasure_scope.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
