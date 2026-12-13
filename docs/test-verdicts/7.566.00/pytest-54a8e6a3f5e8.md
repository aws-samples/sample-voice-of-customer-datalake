---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_is_refused_by_the_split[marked]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_is_refused_by_the_split[marked]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The move's 409 carries Retry-After, telling the caller to retry a refusal that is for good. In the scratch tree: (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the line is the same; _MovedRefusal.__init__ now takes a keyword-only `message`, which broke the diff's context.)

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -195,1 +195,1 @@
-        self.headers: dict[str, str] = {}
+        self.headers: dict[str, str] = {'Retry-After': str(DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS)}  # voc-eval2 break
```

## Red

```
_ test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_is_refused_by_the_split[marked] _
<scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py:311: in test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_is_refused_by_the_split
    assert (required.value.status_code, required.value.code, required.value.headers) == (409, 'workspace_required', {})
E   AssertionError: assert (409, 'worksp...After': '60'}) == (409, 'worksp...required', {})
E     
E     At index 2 diff: {'Retry-After': '60'} != {}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_is_refused_by_the_split[marked]
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_is_refused_by_the_split[marked]
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: refuse_after_the_move(ROUTE_MOVED) raises WorkspaceRequired with (409, workspace_required, {}) and its sentence; moved-even and grouped messages; shared goes on; the mark read once.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19), for its own evaluator, voc-eval2: 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 8bd0371c at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.566.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
