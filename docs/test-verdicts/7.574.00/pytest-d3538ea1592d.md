---
item: 7.574.00
test: voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_the_streams_answer_after_the_move_is_the_servers
digest: 9baafed908f7a74f1399334c4780f5e2902ce8cc5fb74660ca59ef55d703d482
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: b9d92a780
tree: 045d780aac5427655dd56c08b290cf6c5fd4979c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice D (7.574.00, voc-mp-e; docs/multi-workspace.md (e4)): once the deployment has moved into its default workspace (the cut-over's mark), the chat stream answers a run naming no workspace the 409 `workspace_required` and its moved sentences point to default, the stream's and the plan step's agents calls name the workspace, and a deployment token's global MCP call is refused, saying how to make one in default; under M3's hold each answers the retryable freeze, and an unreadable mark never lets a call through.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_the_streams_answer_after_the_move_is_the_servers
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

The stream's 409 code after the move no longer matches the server's WORKSPACE_REQUIRED_CODE. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -289,1 +289,1 @@
-export const WORKSPACE_REQUIRED_CODE = 'workspace_required';
+export const WORKSPACE_REQUIRED_CODE = 'workspace_needed'; // voc-eval2 break
```

## Red

```
____________ test_the_streams_answer_after_the_move_is_the_servers _____________
<scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py:95: in test_the_streams_answer_after_the_move_is_the_servers
    assert (_text(source, 'WORKSPACE_REQUIRED_CODE'), _text(source, 'WORKSPACE_REQUIRED_MESSAGE')) == (
E   AssertionError: assert ('workspace_n...space first.') == ('workspace_r...space first.')
E     
E     At index 0 diff: 'workspace_needed' != 'workspace_required'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_the_streams_answer_after_the_move_is_the_servers
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_the_streams_answer_after_the_move_is_the_servers
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the stream's 409 code after the move no longer matches the server's WORKSPACE_REQUIRED_CODE.).
- **real_path**: it drives the product's own code (deployment-freeze.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert (_text(source, 'WORKSPACE_REQUIRED_CODE'), _text(source, 'WORKSPACE_REQUIRED_MESSAGE')) == (deployment_freeze.WORKSPACE_REQUIRED_CODE, ...)`: 'workspace_needed' != 'workspace_required'.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
