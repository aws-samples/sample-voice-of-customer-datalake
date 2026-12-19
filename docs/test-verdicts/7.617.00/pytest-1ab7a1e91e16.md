---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_on.py::test_a_marked_workspace_is_listed_once_with_its_latest_since
digest: c89ed3ab9b631e3976a0fbfeca13cdf97c826b713adb0723cc4f580ab8e49f49
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_on.py::test_a_marked_workspace_is_listed_once_with_its_latest_since
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

A second mark keeps the first `since` (`if_not_exists`) instead of setting it anew. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_on.py
+++ b/voc-datalake/lambda/shared/agents_on.py
@@ -39,1 +39,1 @@
-    table.put_item(Item={**registry_key(ws), 'workspace_id': ws, 'since': now_iso})
+    table.update_item(Key=registry_key(ws), UpdateExpression='SET workspace_id = :ws, since = if_not_exists(since, :now) REMOVE idle_since', ExpressionAttributeValues={':ws': ws, ':now': now_iso})
```

## Red

```
_________ test_a_marked_workspace_is_listed_once_with_its_latest_since _________
<scratch>/voc-datalake/lambda/shared/test/test_agents_on.py:28: in test_a_marked_workspace_is_listed_once_with_its_latest_since
    assert agents_on.listed(table) == ([(A, '2026-12-19T11:00:00+00:00'), (B, '2026-12-19T10:00:00+00:00')], None)
E   AssertionError: assert ([('ws_01JD8X...0:00')], None) == ([('ws_01JD8X...0:00')], None)
E     
E     At index 0 diff: [('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA', '2026-12-19T10:00:00+00:00'), ('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB', '2026-12-19T10:00:00+00:00')] != [('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA', '2026-12-19T11:00:00+00:00'), ('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB', '2026-12-19T10:00:00+00:00')]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_a_marked_workspace_is_listed_once_with_its_latest_since
============================== 1 failed in 1.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_a_marked_workspace_is_listed_once_with_its_latest_since
============================== 1 passed in 1.54s ===============================
```

```
============================== 1 passed in 1.51s ===============================
```

```
============================== 1 passed in 1.52s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a second mark keeps the first `since` (`if_not_exists`) instead of setting it anew).
- **real_path**: it drives the product's own code (agents_on.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
