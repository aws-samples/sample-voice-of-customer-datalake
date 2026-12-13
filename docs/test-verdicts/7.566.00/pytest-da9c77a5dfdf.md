---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept
digest: 373a0e8e2b7e576a82031bdf3857290c3e10560123d339a40615ed872ebca4bb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A failed mark read with no freeze is kept for the 30 seconds like any answer. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -301,8 +301,8 @@
         else:
             moved, marked, failure = self._moved()
             if moved is None:
-                self._read_at = None   # not kept: the next call reads again
-                return FreezeState(frozen=False, moved=None, failure=failure)
+                self._value, self._read_at = FreezeState(frozen=False, moved=None, failure=failure), now
+                return self._value
             self._moved_for_good, self._moved_to = moved, marked
             value = FreezeState(frozen=False, marked=marked, moved=True) if moved else _NOT_FROZEN
         self._value, self._read_at = value, now
```

## Red

```
________ test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept ________
<scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py:263: in test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept
    assert cache.state() == FreezeState(frozen=False, moved=False)   # read again at once, not kept
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert FreezeState(f...'ClientError') == FreezeState(f... failure=None)
E     
E     Omitting 3 identical items, use -vv to show
E     Differing attributes:
E     ['moved']
E     
E     Drill down into differing attribute moved:
E       moved: None != False
FAILED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **tests_item**: The first state is FreezeState(frozen=False, moved=None); the second, read at once, is moved=False (the mark now answers None); 2 and 2 reads.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19), for its own evaluator, voc-eval2: 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.566.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 8bd0371c at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
