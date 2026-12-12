---
item: 7.574.00
test: voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on
digest: b5a8ba5bd341f7b665e3c49183e565598f9e9b426c044166149a56ed519e9d64
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: b9d92a780
tree: 045d780aac5427655dd56c08b290cf6c5fd4979c
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice D (7.574.00, voc-mp-e): under M3's freeze, before the cut-over's mark exists, a deployment
token's global MCP call still goes on (the token reads the deployment's current keys; a write meets its domain route's
own freeze refusal).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa).

## Break

The freeze with no mark yet is answered as M3's hold, so the call is refused as retryable instead of going on. In the
scratch tree:

```diff
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -1,1 +1,1 @@
-        if state.marked is not None:
+        if state.marked is not None or True:  # voc-eval2 break
```

## Red

The break above, run alone:

```
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py:87: in test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py:33: in _check
<scratch>/voc-datalake/lambda/api/mcp_global_handler.py:569: in _check_allowed
<scratch>/voc-datalake/lambda/api/mcp_global_handler.py:564: in _deployment_token_moved
<scratch>/voc-datalake/lambda/api/mcp_global_handler.py:484: in _deployment_moved
    raise DeploymentMovingRoute(DEPLOYMENT_MOVING_MESSAGE, DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS)
E   mcp_global_handler.DeploymentMovingRoute: This deployment is moving into its workspace; please try again shortly.
```

## Reasons

REJECT (train 55, voc-eval2/1, at b9d92a780):

- **fails_on_break (false): the test has no assertion of its own.** Its body is `freeze(True, mark=None)` then
  `_check()`; any break of its rule (the call going on) can only fail it by the product's own `DeploymentMovingRoute`
  (or `ToolDenied`) escaping `_check_allowed` through the helper, as the Red above shows. That is a raised refusal, not
  the test's assertion, so it is not an acceptable red, as for 7.567.00's `[switch-on]` seams test.
- **The test-shape fix (for the item's author; the behaviour is unchanged):** catch the refusal and fail on it, for instance
  `try: _check()` / `except (h.DeploymentMovingRoute, h.ToolDenied) as refused: pytest.fail(f'refused: {refused}')`,
  then assert what going on means (the reads the file's own fakes count, as its other tests assert them).
- It opens no gap: the slice's unit layer is covered by its other 38 tests, judged at this train.
