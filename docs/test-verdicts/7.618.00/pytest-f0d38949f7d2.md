---
item: 7.618.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheEngineeringAgentsReviewsInTheirPass::test_a_thresholds_run_carries_the_workspaces_bug_reports
digest: dc056876e26163a71447b5a0199ecde3b0ec88934c97110f4c8f9c8859e39f9e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheEngineeringAgentsReviewsInTheirPass::test_a_thresholds_run_carries_the_workspaces_bug_reports
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with voc-mp-d's seven, voc-mp-g's resume-mark pin, frame wait, cursor v3 and engineering reads fix, and voc-mp-e's S1 applied) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

An engineering agent's run reads its reviews in the deployment's keys, not its pass's workspace's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -336,1 +336,1 @@
-                                eng_runs.MAX_FEEDBACK_IDS, feedback_type=kind, workspace=ctx.workspace)
+                                eng_runs.MAX_FEEDBACK_IDS, feedback_type=kind)
```

## Red

```
_ TestTheEngineeringAgentsReviewsInTheirPass.test_a_thresholds_run_carries_the_workspaces_bug_reports _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:200: in test_a_thresholds_run_carries_the_workspaces_bug_reports
    assert (feedback.count, feedback.ids) == (1, ('fb_ws',))
E   AssertionError: assert (1, ('fb_deployment',)) == (1, ('fb_ws',))
E     
E     At index 1 diff: ('fb_deployment',) != ('fb_ws',)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheEngineeringAgentsReviewsInTheirPass::test_a_thresholds_run_carries_the_workspaces_bug_reports
============================== 1 failed in 1.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestTheEngineeringAgentsReviewsInTheirPass::test_a_thresholds_run_carries_the_workspaces_bug_reports
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (the heartbeat's registry walk and an engineering agent's reads in its pass)'s rules, the one the break above breaks (an engineering agent's run reads its reviews in the deployment's keys, not its pass's workspace's).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree b604a50a at d127bfa7cfe6f8d85747997b9885d2978e8e367a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
