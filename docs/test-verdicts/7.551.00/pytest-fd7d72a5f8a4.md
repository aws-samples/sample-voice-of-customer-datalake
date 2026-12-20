---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
digest: d5b874370be465f437df855c6c30afdc4aa6c5c767f3d90a720e42ccf90d89cf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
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
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -491,1 +491,1 @@
-    if deployment_freeze_routes.always_refused(route) or workspace is None:
+    if workspace is None:
```

## Red

```
________ test_a_route_the_deployment_owns_is_refused_with_a_header_too _________
<scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py:271: in test_a_route_the_deployment_owns_is_refused_with_a_header_too
    assert result['statusCode'] == 503
E   assert 200 == 503
FAILED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
============================== 1 failed in 1.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_route_the_deployment_owns_is_refused_with_a_header_too
============================== 1 passed in 1.56s ===============================
```

```
============================== 1 passed in 1.49s ===============================
```

```
============================== 1 passed in 1.49s ===============================
```

## Reasons

- **Tests the item.** A route the deployment owns is refused with a header too.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the middleware refuses only writes naming no workspace, so a route the deployment owns goes on with a header), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00, taken for voc-eval/248 (voc-eval's 21:53 note, which left 7.566.00's moved entries to voc-eval2): a later carry edited this test's file or its chain, which moved its digest.
- **Refitted** by voc-eval2/1 at 0e0dec2a1: the Break above is the earlier one's rule on the freeze gate as voc-mp-d's eighth 7.618.00 hand-over left it (the same rule (a route the deployment owns is refused only without a header), on the same line, whose comment below voc-mp-d's eighth hand-over lengthened); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree b604a50a at d127bfa7cfe6f8d85747997b9885d2978e8e367a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
