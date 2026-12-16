---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_governed_write_route_is_in_exactly_one_class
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_governed_write_route_is_in_exactly_one_class
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

class_of reads a shared DELETE route (a plan's delete, a participants list's delete) as moved, not shared, so the class it answers no longer matches the table the route is placed in. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze_routes.py b/voc-datalake/lambda/shared/deployment_freeze_routes.py
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -538,7 +538,7 @@
 def class_of(route: str) -> str:
     """``route``'s class after the move: ``ROUTE_SHARED``, ``ROUTE_MOVED_EVEN``, or ``ROUTE_MOVED`` for every other
     (the fail-safe default; ``MOVED_HONOURING_THE_HEADER`` names the ones the freeze refuses with a header)."""
-    if route in _SHARED_KEYS:
+    if route in _SHARED_KEYS and not route.startswith('DELETE '):
         return ROUTE_SHARED
     return ROUTE_MOVED_EVEN if route in _MOVED_EVEN else ROUTE_MOVED
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py F             [100%]
voc-datalake/lambda/api/test/test_route_split_inventory.py:175: in test_every_governed_write_route_is_in_exactly_one_class
E   AssertionError: ('participants_ask_routes.py', 'DELETE /participants/asks/<ask_id>')
E   assert 'moved' == 'shared'
E     
E     - shared
E     + moved
FAILED voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_governed_write_route_is_in_exactly_one_class
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `deployment_freeze_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py .             [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py .             [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py .             [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: No route is in two classes, every entry is a governed route, and class_of of each governed route is the class of the table it is in.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 94f71b76 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
