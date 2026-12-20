---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_after_the_move_a_header_cannot_carry_a_write_into_the_deployments_old_keys[bogus]
digest: 7b6ee26ec3b87707411f348e481893e1db54fd1eacbb544632f2c822a06ebb16
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_api_freeze.py::test_after_the_move_a_header_cannot_carry_a_write_into_the_deployments_old_keys[bogus]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The projects seam refuses a headed write that lands in the deployment's rows as one that named no workspace (workspace_required), as if a header would help: it already sent one. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -700,1 +700,1 @@
-        refuse_after_the_move(ROUTE_MOVED_EVEN, message=PROJECTS_MOVED_MESSAGE)
+        refuse_after_the_move(ROUTE_MOVED, message=PROJECTS_MOVED_MESSAGE)
```

## Red

```
_ test_after_the_move_a_header_cannot_carry_a_write_into_the_deployments_old_keys[bogus] _
<scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py:337: in test_after_the_move_a_header_cannot_carry_a_write_into_the_deployments_old_keys
    assert (result['statusCode'], body['code'], ran) == (409, 'moved_into_default', [])
E   AssertionError: assert (409, 'worksp...required', []) == (409, 'moved_..._default', [])
E     
E     At index 1 diff: 'workspace_required' != 'moved_into_default'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_after_the_move_a_header_cannot_carry_a_write_into_the_deployments_old_keys[bogus]
============================== 1 failed in 1.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_after_the_move_a_header_cannot_carry_a_write_into_the_deployments_old_keys[bogus]
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 1.49s ===============================
```

```
============================== 1 passed in 1.49s ===============================
```

## Reasons

- **tests_item**: With a bogus header the seam answers (409, moved_into_default, []) with PROJECTS_MOVED_MESSAGE.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 15c13dce at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
