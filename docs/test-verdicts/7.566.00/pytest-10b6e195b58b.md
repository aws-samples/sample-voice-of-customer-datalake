---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_mark_that_cannot_be_read_refuses_a_moved_write_503_and_a_shared_one_goes_on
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_mark_that_cannot_be_read_refuses_a_moved_write_503_and_a_shared_one_goes_on
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

With no freeze, a mark read that fails reads as moved (and is kept), not as unknown. (Refitted to 9b39c653f, slice A carried as 7.566.00 with its landing fix and slice B's first half on it: the same break of the same rule.) In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -322,7 +322,7 @@
         except Exception as error:  # noqa: BLE001 - a failed read answers unknown, never not moved
             from shared.migration_mark import MalformedMark  # at first use: shared/aws.py loads Powertools
 
-            return (True, None, None) if isinstance(error, MalformedMark) else (None, None, type(error).__name__)
+            return True, None, None
         return marked is not None, marked, None
 
     def _marked(self) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py F       [100%]
voc-datalake/lambda/api/test/test_route_split_after_the_close.py:251: in test_a_mark_that_cannot_be_read_refuses_a_moved_write_503_and_a_shared_one_goes_on
E   AssertionError: assert (409, 'workspace_required') == (503, 'deployment_moving')
E     
E     At index 0 diff: 409 != 503
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_mark_that_cannot_be_read_refuses_a_moved_write_503_and_a_shared_one_goes_on
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.07s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A moved write answers (503, deployment_moving) while the mark cannot be read; a shared one 200.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval/248 on voc-lead's train 55 (at 59f896d7e), for its own evaluator, voc-eval2: 7.575.00 (slices A and B's review follow-ups) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
