---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_placement_honouring_the_header_is_a_family_that_moves
digest: 5740cf74a0141cb195225428fa2229afd2dc8ad1919101d18f8011124fd62af6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_placement_honouring_the_header_is_a_family_that_moves
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A new plan's placement holds its flow to the plans family (kept), not to the agents (moved). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -496,7 +496,7 @@
-MOVED_HONOURING_THE_HEADER: Final[dict[str, dict[str, Placement]]] = {
-    'agents_handler.py': _place(
-        "a new plan reads the header (_approval_workspace); its rows are kept, but its agents steps run the "
-        "deployment's agents, which moved: the plan-step Lambda calls the agents API without the header "
-        "(internal-api.ts deploymentScoped), so a plan made with a header is created but its first agents step "
-        'answers the 409 until slice D', 'voc-agents', 'plans', 'POST /agents/plans', flow='agents'),
-}
+MOVED_HONOURING_THE_HEADER: Final[dict[str, dict[str, Placement]]] = {
+    'agents_handler.py': _place(
+        "a new plan reads the header (_approval_workspace); its rows are kept, but its agents steps run the "
+        "deployment's agents, which moved: the plan-step Lambda calls the agents API without the header "
+        "(internal-api.ts deploymentScoped), so a plan made with a header is created but its first agents step "
+        'answers the 409 until slice D', 'voc-agents', 'plans', 'POST /agents/plans', flow='plans'),
+}
```

## Red

```
____ test_every_moved_placement_honouring_the_header_is_a_family_that_moves ____
<scratch>/voc-datalake/lambda/api/test/test_route_split_inventory.py:121: in test_every_moved_placement_honouring_the_header_is_a_family_that_moves
    assert misplaced(families, _entries(MOVED_HONOURING_THE_HEADER), shared=False) == []
E   AssertionError: assert ['agents_hand...agents plans'] == []
E     
E     Left contains one more item: 'agents_handler.py POST /agents/plans: voc-agents plans'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_placement_honouring_the_header_is_a_family_that_moves
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_placement_honouring_the_header_is_a_family_that_moves
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

## Reasons

- **tests_item**: misplaced(...MOVED_HONOURING_THE_HEADER, shared=False) == [].
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
