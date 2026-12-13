---
item: 7.581.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_once_moved_a_scope_the_mark_does_not_name_wakes_no_agent_there[another-workspace]
digest: 8d969ddd37061050b9af4ab26d0ea00eb1d8d7f362dfad1f8c8f09e575dd0f23
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C1 (7.581.00, voc-mp-d's working 7.598.00; docs/multi-workspace.md (e4), "The scheduled jobs"): after the cut-over's mark, every scheduled job leaves the deployment's branch, not only while frozen (the ingestion ticks, Radar, the memory scanner and retention, the brief dispatch, the heartbeat, the adoption rollup), through `shared/migration_mark.deployment_branch_closed` (the freeze, then the mark, uncached; any mark row is moved; a failed read raises); each role reads the mark; the cost rollup reads the freeze alone and keeps writing `DEPLOYMENT#COST`; the heartbeat's default pass runs only in the workspace the mark names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_once_moved_a_scope_the_mark_does_not_name_wakes_no_agent_there[another-workspace]'
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

Once moved, default's pass runs in any engineering scope while the mark names any workspace, not only the marked one. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -653,1 +653,1 @@
-    if marked == default.ws:
+    if marked is not None:  # voc-eval2 break
```

## Red

```
_ test_once_moved_a_scope_the_mark_does_not_name_wakes_no_agent_there[another-workspace] _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py:136: in test_once_moved_a_scope_the_mark_does_not_name_wakes_no_agent_there
    listing.assert_not_called()
E   AssertionError: Expected 'list_agents' to not have been called. Called 1 times.
E   Calls: [call(<MagicMock name='agents' id='260883766953696'>, workspace=WorkspaceScope(ws='ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'))].
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_once_moved_a_scope_the_mark_does_not_name_wakes_no_agent_there[another-workspace]
============================== 1 failed in 0.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_once_moved_a_scope_the_mark_does_not_name_wakes_no_agent_there[another-workspace]
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: listing.assert_not_called() fails because the agents are listed with workspace=DEFAULT while the mark names OTHER.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
