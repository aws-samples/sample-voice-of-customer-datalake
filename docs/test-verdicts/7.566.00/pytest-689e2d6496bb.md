---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_even_placement_is_a_family_that_moves
digest: a6fdefe8e5011306e8151d0e7a453fce2cf1065279b354452a8617e8e38643c4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

The route split, slice A (7.580.00, landed as 7.566.00; voc-mp-d, M3-2's precondition (e4)): after the cut-over's move,
a moved route naming no workspace answers a non-retryable 409 `workspace_required`, the shared routes stay allowed, and
each route's placement is one table line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_even_placement_is_a_family_that_moves
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

POST /users and the group change are placed moved even with a header on the Cognito accounts, an outside family the deployment keeps. (Refitted to 9b39c653f, slice A carried as 7.566.00 with its landing fix and slice B's first half on it: the same break of the same rule.) In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze_routes.py b/voc-datalake/lambda/shared/deployment_freeze_routes.py
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -445,7 +445,7 @@
         'voc-feature-requests', 'feedback_boards', 'POST /feature-requests/<request_id>/promote',
         message=REQUESTS_MOVED_MESSAGE),
     'users_handler.py': _place("a new user or a group change: default's members are its own now (its members page)",
-                               OUTSIDE, 'members', 'POST /users', 'PUT /users/<username>/group',
+                               OUTSIDE, 'cognito_accounts', 'POST /users', 'PUT /users/<username>/group',
                                message=MEMBERS_MOVED_MESSAGE),
     'agents_handler.py': {
         **_place(_ENGINEERING_MOVED, 'voc-agents', 'engineering',
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py F             [100%]
voc-datalake/lambda/api/test/test_route_split_inventory.py:117: in test_every_moved_even_placement_is_a_family_that_moves
E   AssertionError: assert ['users_handl...ito_accounts'] == []
E     
E     Left contains 2 more items, first extra item: 'users_handler.py POST /users: outside cognito_accounts'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_even_placement_is_a_family_that_moves
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `deployment_freeze_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py .             [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py .             [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py .             [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: misplaced(...MOVED_EVEN_WITH_A_HEADER, shared=False) == [].
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 94f71b76 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
