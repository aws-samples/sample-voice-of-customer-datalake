---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_moved_write_naming_no_workspace_is_refused_409_and_writes_nothing
digest: 59fdc55e6b19baf7ae61e30ab4b67bd258d60f01b07e25fbb896715dd1ce487a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 59f896d7e
tree: d8940c411a27d74b0f53f3a93f6e09debbda295d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_moved_write_naming_no_workspace_is_refused_409_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The resolver's middleware asks only the freeze for a write naming no workspace: after the close (no freeze) nothing refuses it. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -416,7 +416,7 @@
         route_class = deployment_freeze_routes.class_of(route)
         if workspace is not None and route_class != deployment_freeze.ROUTE_MOVED_EVEN:
             route_class = deployment_freeze.ROUTE_SHARED
-        deployment_freeze.refuse_after_the_move(route_class, message=deployment_freeze_routes.moved_message(route))
+        deployment_freeze.refuse_while_frozen()
         return next_middleware(app)
     deployment_freeze.refuse_while_frozen(workspace)
     with deployment_freeze.deployment_write_pending():
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py F       [100%]
voc-datalake/lambda/api/test/test_route_split_after_the_close.py:125: in test_a_moved_write_naming_no_workspace_is_refused_409_and_writes_nothing
E   AssertionError: assert (200, {'succe..._track': []}}) == (409, {'succe...pace first.'})
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_moved_write_naming_no_workspace_is_refused_409_and_writes_nothing
========================= 1 failed, 1 warning in 1.38s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.35s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.34s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: PUT /settings/brand with no header answers (409, workspace_required body) and the tables are unchanged.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval/248 on voc-lead's train 55 (at 59f896d7e), for its own evaluator, voc-eval2: 7.575.00 (slices A and B's review follow-ups) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
