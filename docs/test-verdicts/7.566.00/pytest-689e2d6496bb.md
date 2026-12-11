---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_even_placement_is_a_family_that_moves
digest: 5740cf74a0141cb195225428fa2229afd2dc8ad1919101d18f8011124fd62af6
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
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -442,1 +442,1 @@
-                               OUTSIDE, 'members', 'POST /users', 'PUT /users/<username>/group',
+                               OUTSIDE, 'cognito_accounts', 'POST /users', 'PUT /users/<username>/group',
```

## Red

```
____________ test_every_moved_even_placement_is_a_family_that_moves ____________
<scratch>/voc-datalake/lambda/api/test/test_route_split_inventory.py:117: in test_every_moved_even_placement_is_a_family_that_moves
    assert misplaced(families, _entries(MOVED_EVEN_WITH_A_HEADER), shared=False) == []
E   AssertionError: assert ['users_handl...ito_accounts'] == []
E     
E     Left contains 2 more items, first extra item: 'users_handler.py POST /users: outside cognito_accounts'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_even_placement_is_a_family_that_moves
============================== 1 failed in 0.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_even_placement_is_a_family_that_moves
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

## Reasons

- **tests_item**: misplaced(...MOVED_EVEN_WITH_A_HEADER, shared=False) == [].
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
