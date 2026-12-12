---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A deployment erasure while the move cannot be told is refused for good (409 moved_into_default), not the retryable 503. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2967,7 +2967,7 @@
         return
     moved = deployment_freeze.deployment_moved(reason='write')
     if moved is None:
-        raise deployment_freeze.DeploymentMoving
+        raise ConflictError(ERASURE_PAST_THE_MOVE, code=deployment_freeze.MOVED_INTO_DEFAULT_CODE)
     if moved:
         message = WHOLE_SOURCE_PAST_THE_MOVE if field == SOURCE_FIELD else ERASURE_PAST_THE_MOVE
         raise ConflictError(message, code=deployment_freeze.MOVED_INTO_DEFAULT_CODE)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py F       [100%]
voc-datalake/lambda/api/test/test_route_split_after_the_close.py:210: in test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503
E   AssertionError: assert (409, 'moved_into_default') == (503, 'deployment_moving')
E     
E     At index 0 diff: 409 != 503
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: (503, deployment_moving), no invoke, DeploymentFreezeUnreadable counted.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval/248 on voc-lead's train 55 (at 59f896d7e), for its own evaluator, voc-eval2: 7.575.00 (slices A and B's review follow-ups) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
