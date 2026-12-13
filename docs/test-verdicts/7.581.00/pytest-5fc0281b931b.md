---
item: 7.581.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_once_moved_the_deployments_pass_is_skipped_and_defaults_still_runs
digest: 527b85231bc063356e097297e9e23fc7f700879de12d10281b3e38796f0afc7a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_once_moved_the_deployments_pass_is_skipped_and_defaults_still_runs
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

Once moved, default's pass never runs, even in the workspace the mark names. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -630,2 +630,2 @@
-    if marked == default.ws:
-        return True
+    if marked == default.ws:
+        return False  # voc-eval2 break
```

## Red

```
___ test_once_moved_the_deployments_pass_is_skipped_and_defaults_still_runs ____
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py:95: in test_once_moved_the_deployments_pass_is_skipped_and_defaults_still_runs
    listing.assert_called_once_with(tick.table, workspace=DEFAULT)
E   AssertionError: Expected 'list_agents' to be called once. Called 0 times.
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_once_moved_the_deployments_pass_is_skipped_and_defaults_still_runs
============================== 1 failed in 0.87s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_once_moved_the_deployments_pass_is_skipped_and_defaults_still_runs
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule) it fails at its own assertion: listing.assert_called_once_with(tick.table, workspace=DEFAULT) fails because no scope is listed. The earlier Key == MARK_KEY assertion still holds, since the last GetItem is the marked_workspace read.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
