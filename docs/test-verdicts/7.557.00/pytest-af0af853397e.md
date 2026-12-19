---
item: 7.557.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write
digest: 911e98e94b4fba95fa14fffc67dc0388bb1b03bcedbf0e02fbd202f08b83d3c3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's feedback boards take writes (7.557.00, voc-mp-g, the owner's F3 (a) and viewers (a)): a member or a viewer files and +1s in the workspace, an admitted visitor of an open board on its public page files and +1s there alone, never in another workspace or on a board its audience hides; exactly five writes opt in to the public page.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write
```

Every run below is this command, run from the root of a scratch tree checked out at 7bbe541a2 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

DELETE …/supports/<support_id> no longer opts in to public_write, so a public board page's visitor cannot remove their own +1 (the 400 NOT_ON_PUBLIC_BOARD). In the scratch tree:.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_routes.py b/voc-datalake/lambda/shared/feature_requests_routes.py
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -354,7 +354,7 @@
 @app.delete('/feature-requests/<request_id>/supports/<support_id>')
 @tracer.capture_method
 def delete_support_route(request_id: str, support_id: str):
-    scope = _scope(write=True, public_write=True)  # a public board page's visitor may remove their own
+    scope = _scope(write=True)
     _, board = _scoped(scope, request_id)
     current = get_support(scope.table, request_id, _support_id(support_id), workspace=scope.workspace)
     _own_or_admin(scope.viewer, current.get('email'))
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py F   [100%]
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:483: in test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write
E   AssertionError: assert [('post', '/f...support_id>')] == [('delete', '...support_id>')]
E     
E     At index 0 diff: ('post', '/feature-requests') != ('delete', '/feature-requests/<request_id>/supports/<support_id>')
E     Right contains one more item: ('put', '/feature-requests/<request_id>/supports/<support_id>')
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `feature_requests_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

## Reasons

- **tests_item**: The routes that opt in to public_write across the board modules are exactly the five visitor writes, and no helper opts in (strays == {}).
- **real_path**: the feedback boards' own routes (`lambda/shared/feature_requests_routes.py`, `feature_boards_access.py`) through their Lambda's app, on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
