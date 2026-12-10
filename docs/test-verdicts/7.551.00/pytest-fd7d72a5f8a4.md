---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
digest: 601769f049ca41a3d1ad87a874512d324fa0013dc8a98c7a2809def1deee3d04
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the middleware refuses only writes naming no workspace, so a route the deployment owns goes on with a header

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -406,7 +406,7 @@
         if workspace is not None and deployment_freeze_routes.refused_in_the_marked_workspace(route):
             deployment_freeze.refuse_while_frozen(workspace)
         return next_middleware(app)
-    if deployment_freeze_routes.always_refused(route) or workspace is None:
+    if workspace is None:  # voc-eval break
         deployment_freeze.refuse_while_frozen()
         return next_middleware(app)
     deployment_freeze.refuse_while_frozen(workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_freeze.py F                     [100%]
voc-datalake/lambda/shared/test/test_api_freeze.py:225: in test_a_route_the_deployment_owns_is_refused_with_a_header_too
E   assert 200 == 503
FAILED voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_freeze.py .                     [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_freeze.py .                     [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_freeze.py .                     [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A route the deployment owns is refused with a header too.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the middleware refuses only writes naming no workspace, so a route the deployment owns goes on with a header), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
