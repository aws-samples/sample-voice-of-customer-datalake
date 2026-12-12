---
item: 7.574.00
test: voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on
digest: bb709b9975d3e9978d443ed9f903d02061c24986e8dd3517261fe6f3039e1dfc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 59f896d7e
tree: 6e0b06796a3fa915c03b5a155a208bd78c62885e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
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
@@ -483,1 +483,1 @@
-        if state.marked is not None:
+        if state.marked is not None or True:  # voc-eval2 break
```

## Red

```
____ test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on ____
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py:88: in test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on
    _check()
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py:33: in _check
    h._check_allowed(h.ToolCall(TOOL, {}, None), token_row() if row is None else row)
<scratch>/voc-datalake/lambda/api/mcp_global_handler.py:569: in _check_allowed
    if _deployment_token_moved(row):
       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/api/mcp_global_handler.py:564: in _deployment_token_moved
    return _deployment_moved()
           ^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/api/mcp_global_handler.py:484: in _deployment_moved
    raise DeploymentMovingRoute(DEPLOYMENT_MOVING_MESSAGE, DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS)
E   mcp_global_handler.DeploymentMovingRoute: This deployment is moving into its workspace; please try again shortly.

During handling of the above exception, another exception occurred:
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py:90: in test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on
    pytest.fail(f'refused under the freeze with no mark: {refused}')
E   Failed: refused under the freeze with no mark: This deployment is moving into its workspace; please try again shortly.
FAILED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **tests_item**: the test pins slice D's rule under M3's freeze before the mark: a deployment token's call goes on,
  reading the freeze row, the mark and the guard once each.
- **real_path**: it drives `mcp_global_handler.py`'s own `_check_allowed` with only the freeze's store faked by the
  file's fakes; what it asserts is that code's answer and its reads.
- **fails_on_break**: rewritten by voc-mp-e (30b3b5745) to its REJECT record's fix (`….reject-1.md`): it catches the
  refusal and fails at its own `pytest.fail`. On the REJECT's own break, above, it is red there (Red below), where
  before the product's refusal escaped it.
- **not_tautology**: the expected reads are the test's literals; the break changes only the product line above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest of the API suite, named by itself.
