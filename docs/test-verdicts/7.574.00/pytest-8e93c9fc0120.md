---
item: 7.574.00
test: voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_after_the_move_a_deployment_tokens_call_is_refused_saying_how_to_make_one_in_default[a mark naming default]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_after_the_move_a_deployment_tokens_call_is_refused_saying_how_to_make_one_in_default[a mark naming default]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

After the move, a deployment token's tool call is still refused, but with the wrong sentence: not the one saying how to make a new token in default. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -614,1 +614,1 @@
-        raise ToolDenied(REFUSED_AFTER_THE_MOVE)
+        raise ToolDenied(WORKSPACE_NOT_OPEN)  # voc-eval2 break
```

## Red

```
_ test_after_the_move_a_deployment_tokens_call_is_refused_saying_how_to_make_one_in_default[a mark naming default] _
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py:54: in test_after_the_move_a_deployment_tokens_call_is_refused_saying_how_to_make_one_in_default
    assert str(refused.value) == h.REFUSED_AFTER_THE_MOVE
E   assert "This token's...n be read now" == 'This token w... token there.'
E     
E     - This token was made outside any workspace, and this deployment has moved into its default workspace, so what the token would read is no longer current. Open the default workspace, then Connect, MCP & skills (/connect), and make a new token there.
E     + This token's workspace is not open (it is being moved or was deleted): nothing of it can be read now
FAILED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_after_the_move_a_deployment_tokens_call_is_refused_saying_how_to_make_one_in_default[a mark naming default]
============================== 1 failed in 2.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_after_the_move_a_deployment_tokens_call_is_refused_saying_how_to_make_one_in_default[a mark naming default]
============================== 1 passed in 1.73s ===============================
```

```
============================== 1 passed in 1.79s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (after the move, a deployment token's tool call is still refused, but with the wrong sentence: not the one saying how to make a new token in default.).
- **real_path**: it drives the product's own code (mcp_global_handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert str(refused.value) == h.REFUSED_AFTER_THE_MOVE`: the ToolDenied now carries WORKSPACE_NOT_OPEN.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
