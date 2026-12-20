---
item: 7.566.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_after_the_move_a_new_plan_honours_the_header_and_needs_one
digest: 53c2c386dcc7ff7ba395d680f819878ac68c066af2bb04d75ceaa7edbe7881bc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: a4c747b4d15cc0f50f6d15d237a19e9a2603beda
tree: 8411108793cc568efc9a126b3a6130e0ff5d6ec7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_api_freeze.py::test_after_the_move_a_new_plan_honours_the_header_and_needs_one
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Only a shared route keeps going with a header; a moved route the freeze refuses whatever the header (a new plan) is refused after the move with one too. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -497,1 +497,1 @@
-        if workspace is not None and (route_class != deployment_freeze.ROUTE_MOVED_EVEN
+        if workspace is not None and (route_class == deployment_freeze.ROUTE_SHARED
```

## Red

```
_______ test_after_the_move_a_new_plan_honours_the_header_and_needs_one ________
<scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py:359: in test_after_the_move_a_new_plan_honours_the_header_and_needs_one
    assert resolver.resolve(_event('POST', '/agents/plans', workspace=WS), MagicMock())['statusCode'] == 200
E   assert 409 == 200
FAILED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_after_the_move_a_new_plan_honours_the_header_and_needs_one
============================== 1 failed in 1.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_after_the_move_a_new_plan_honours_the_header_and_needs_one
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.43s ===============================
```

## Reasons

- **tests_item**: Frozen with a header 503; moved with no header 409 workspace_required; moved with a header 200; the plan ran once.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Refitted** by voc-eval2/1 at 0e0dec2a1: the Break above is the earlier one's rule on the freeze gate as voc-mp-d's eighth 7.618.00 hand-over left it (the same rule (after the move a header opens only a route already shared, never a moved one), on the condition as it now reads, with the engineering scope's `opened_in` beside it); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 84111087 at a4c747b4d15cc0f50f6d15d237a19e9a2603beda (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
