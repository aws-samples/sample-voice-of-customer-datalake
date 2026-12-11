---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
digest: a6980b384bf0d265022b77937993e316160df48ffc4b0405fc68a826d67918ed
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the middleware refuses only writes naming no workspace, so a route the deployment owns goes on with a header (Refitted at train 51 to the middleware as slice A left it: the same one-line break of the same rule; only the lines after it moved.)

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -409,7 +409,7 @@
         if workspace is not None and deployment_freeze_routes.refused_in_the_marked_workspace(route):
             deployment_freeze.refuse_while_frozen(workspace)
         return next_middleware(app)
-    if deployment_freeze_routes.always_refused(route) or workspace is None:
+    if workspace is None:  # voc-eval break
         # The freeze's refusal, then after the move (a mark row, no freeze) the route's class, on one read: a moved
         # write naming no workspace and a route that ignores the header answer a non-retryable 409, a shared route
         # goes on; with a header only a route moved even with one is refused (route split, slice A).
```

## Red

```
________ test_a_route_the_deployment_owns_is_refused_with_a_header_too _________
<scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py:271: in test_a_route_the_deployment_owns_is_refused_with_a_header_too
    assert result['statusCode'] == 503
E   assert 200 == 503
FAILED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
============================== 1 failed in 0.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** A route the deployment owns is refused with a header too.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the middleware refuses only writes naming no workspace, so a route the deployment owns goes on with a header), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 2ed38228 at 724b6aa1f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00, taken for voc-eval/248 (voc-eval's 21:53 note, which left 7.566.00's moved entries to voc-eval2): a later carry edited this test's file or its chain, which moved its digest.
