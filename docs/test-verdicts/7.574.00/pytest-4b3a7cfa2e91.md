---
item: 7.574.00
test: voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_under_m3s_hold_a_deployment_tokens_call_answers_the_retryable_freeze
digest: 4eb0cab80a2460ac28baaba5af147578e66f641dd44aed872b506df331552de1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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

The route split's slice D (7.574.00, voc-mp-e; docs/multi-workspace.md (e4)): once the deployment has moved into its default workspace (the cut-over's mark), the chat stream answers a run naming no workspace the 409 `workspace_required` and its moved sentences point to default, the stream's and the plan step's agents calls name the workspace, and a deployment token's global MCP call is refused, saying how to make one in default; under M3's hold each answers the retryable freeze, and an unreadable mark never lets a call through.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_under_m3s_hold_a_deployment_tokens_call_answers_the_retryable_freeze
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

Under M3's hold the refusal is still retryable but no longer carries the freeze's own message. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -524,1 +524,1 @@
-            raise DeploymentMovingRoute(DEPLOYMENT_MOVING_MESSAGE, DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS)
+            raise DeploymentMovingRoute('The deployment is moving', DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS)  # voc-eval2 break
```

## Red

```
__ test_under_m3s_hold_a_deployment_tokens_call_answers_the_retryable_freeze ___
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py:70: in test_under_m3s_hold_a_deployment_tokens_call_answers_the_retryable_freeze
    assert (moving.value.message, moving.value.retry_after) == (deployment_freeze.DEPLOYMENT_MOVING_MESSAGE,
E   AssertionError: assert ('The deploym...s moving', 60) == ('This deploy...shortly.', 60)
E     
E     At index 0 diff: 'The deployment is moving' != 'This deployment is moving into its workspace; please try again shortly.'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_under_m3s_hold_a_deployment_tokens_call_answers_the_retryable_freeze
============================== 1 failed in 1.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_under_m3s_hold_a_deployment_tokens_call_answers_the_retryable_freeze
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (under M3's hold the refusal is still retryable but no longer carries the freeze's own message.).
- **real_path**: it drives the product's own code (mcp_global_handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert (moving.value.message, moving.value.retry_after) == (deployment_freeze.DEPLOYMENT_MOVING_MESSAGE, ...)`: the message differs. The catalogue 503 test does not check the message, so it stays green.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
