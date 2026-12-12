---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept
digest: 373a0e8e2b7e576a82031bdf3857290c3e10560123d339a40615ed872ebca4bb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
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
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py F              [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze.py:263: in test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept
E   AssertionError: assert FreezeState(f...'ClientError') == FreezeState(f... failure=None)
E     
E     Omitting 3 identical items, use -vv to show
E     Differing attributes:
E     ['moved']
E     
E     Drill down into differing attribute moved:
E       moved: None != False
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.37s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: The first state is FreezeState(frozen=False, moved=None); the second, read at once, is moved=False (the mark now answers None); 2 and 2 reads.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19), for its own evaluator, voc-eval2: 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
