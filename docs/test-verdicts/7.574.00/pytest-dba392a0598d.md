---
item: 7.574.00
test: voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_a_token_made_inside_a_workspace_is_told_what_holds_for_agent_runs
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_a_token_made_inside_a_workspace_is_told_what_holds_for_agent_runs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

The sentence telling a workspace token about agent runs drops its last word. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/mcp_global_handler.py
+++ b/voc-datalake/lambda/api/mcp_global_handler.py
@@ -464,1 +464,1 @@
-                                    'started by one of its admins, signed in, never by a token')
+                                    'started by one of its admins, signed in, never by a')
```

## Red

```
____ test_a_token_made_inside_a_workspace_is_told_what_holds_for_agent_runs ____
<scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py:135: in test_a_token_made_inside_a_workspace_is_told_what_holds_for_agent_runs
    assert h.REFUSED_INSIDE_A_WORKSPACE.format(tool='agents_run') == (
E   AssertionError: assert 'agents_run i...n, never by a' == 'agents_run i...er by a token'
E     
E     Skipping 119 identical leading characters in diff, use -v to show
E     -  never by a token
E     ?            ------
E     +  never by a
FAILED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_a_token_made_inside_a_workspace_is_told_what_holds_for_agent_runs
============================== 1 failed in 1.84s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_mcp_global_deployment_token_moved.py::test_a_token_made_inside_a_workspace_is_told_what_holds_for_agent_runs
============================== 1 passed in 1.77s ===============================
```

```
============================== 1 passed in 1.97s ===============================
```

```
============================== 1 passed in 1.85s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the sentence telling a workspace token about agent runs drops its last word.).
- **real_path**: it drives the product's own code (mcp_global_handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert h.REFUSED_INSIDE_A_WORKSPACE.format(tool='agents_run') == ('... so no token can start one there')`: ' there' is missing.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 243444ff4: the Break above is the earlier one's rule on the code as 7.617.00 (W1a, and the document generator's paging) left it (the same rule (the sentence telling a workspace token about agent runs drops its last word), on the sentence W1a (7.617.00) wrote); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
