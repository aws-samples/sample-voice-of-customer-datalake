---
item: 7.551.00
test: voc-datalake/lambda/api/test/test_freeze_projects_and_reviews.py::test_under_the_freeze_a_reviewers_comment_on_the_deployments_link_is_refused_and_writes_nothing
digest: ae447029d3e8f64d35638ba8f599721c31a12c1b05720391499b4f3e5822fcdb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_freeze_projects_and_reviews.py::test_under_the_freeze_a_reviewers_comment_on_the_deployments_link_is_refused_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

A reviewer's write checks the freeze only for a workspace's link, so the deployment's link takes comments under the freeze.

```diff
diff --git a/voc-datalake/lambda/shared/document_review_routes.py b/voc-datalake/lambda/shared/document_review_routes.py
--- a/voc-datalake/lambda/shared/document_review_routes.py
+++ b/voc-datalake/lambda/shared/document_review_routes.py
@@ -291,7 +291,8 @@
     keeps its text, and the reviewer sends it again. After the move a deployment's link answers the non-retryable
     409 ``moved_into_default`` (``refuse_row_routed``)."""
     viewer, share, workspace = _reviewer(share_id)
-    deployment_freeze.refuse_row_routed(None if workspace is None else workspace.ws)
+    if workspace is not None:  # voc-eval break
+        deployment_freeze.refuse_row_routed(workspace.ws)
     return viewer, share, workspace
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_projects_and_reviews.py F       [100%]
voc-datalake/lambda/api/test/test_freeze_projects_and_reviews.py:109: in test_under_the_freeze_a_reviewers_comment_on_the_deployments_link_is_refused_and_writes_nothing
E   AssertionError: assert (200, {'threa...on': 1, ...}}) == (503, {'succe...y_after': 60})
E     
E     At index 0 diff: 200 != 503
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_freeze_projects_and_reviews.py::test_under_the_freeze_a_reviewers_comment_on_the_deployments_link_is_refused_and_writes_nothing
========================= 1 failed, 1 warning in 0.94s =========================
```

## Green

After `document_review_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_projects_and_reviews.py .       [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_projects_and_reviews.py .       [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_projects_and_reviews.py .       [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

## Reasons

- **Tests the item.** Under the freeze a reviewers comment on the deployments link is refused and writes nothing.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a reviewer's write checks the freeze only for a workspace's link, so the deployment's link takes comments under the freeze), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e with 7.615.00 in the tree, its 11 new files staged): the train moved this test's digest, and its earlier Break no longer places in today's file (refuse_while_frozen became refuse_row_routed there). The Break is the same rule written against today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
