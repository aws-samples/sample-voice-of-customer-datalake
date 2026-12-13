---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_route_refused_with_a_header_has_a_class_of_its_own
digest: 5740cf74a0141cb195225428fa2229afd2dc8ad1919101d18f8011124fd62af6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 8df117e84
tree: 94f71b765b60ff9e8fad610299875966d171cd1f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_route_refused_with_a_header_has_a_class_of_its_own
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A new plan loses its placement after the move: a route the freeze refuses with a header is left in no class table (class_of still answers moved by its default). In the scratch tree: (Refitted at train 57, to the code as 3g3-c slice 2b left it: the same break of the same rule; the table is still at lines 496-502, but its reason text was reworded for slice D, so the old removed lines no longer match; emptying it is the same break.)

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -496,7 +496,1 @@
-MOVED_HONOURING_THE_HEADER: Final[dict[str, dict[str, Placement]]] = {
-    'agents_handler.py': _place(
-        "a new plan reads the header (_approval_workspace); its rows are kept, and its agents steps run "
-        "default's agents: once moved the plan-step Lambda sends the plan's own workspace as the header "
-        "(internal-api.ts deploymentScoped, the route split's slice D), so a plan made with a header runs its "
-        'agents steps in default', 'voc-agents', 'plans', 'POST /agents/plans', flow='agents'),
-}
+MOVED_HONOURING_THE_HEADER: Final[dict[str, dict[str, Placement]]] = {}
```

## Red

```
________ test_every_route_refused_with_a_header_has_a_class_of_its_own _________
<scratch>/voc-datalake/lambda/api/test/test_route_split_inventory.py:187: in test_every_route_refused_with_a_header_has_a_class_of_its_own
    assert sorted(_always_keys() - placed) == []
E   AssertionError: assert [('agents_han...gents/plans')] == []
E     
E     Left contains one more item: ('agents_handler.py', 'POST /agents/plans')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_route_refused_with_a_header_has_a_class_of_its_own
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_route_refused_with_a_header_has_a_class_of_its_own
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

## Reasons

- **tests_item**: _always_keys() minus every placed key (shared, moved even, moved honouring) == [].
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 94f71b76 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
