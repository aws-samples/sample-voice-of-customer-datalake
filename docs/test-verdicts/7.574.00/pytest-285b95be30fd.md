---
item: 7.574.00
test: voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_moved_sentences_are_the_servers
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_moved_sentences_are_the_servers
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (045d780aa: b9d92a780 with slice D's fix
staged), the gate's own pinned command. The author's tree was not edited.

## Break

The stream's copy of SHARED_UNTIL_SWITCHED_MOVED no longer matches the server's sentence word for word. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
@@ -49,1 +49,1 @@
-  + 'workspaces are switched on: do this in the default workspace.';
+  + 'workspaces are switched on: do this in a workspace.'; // voc-eval2 break
```

## Red

```
___________________ test_its_moved_sentences_are_the_servers ___________________
<scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py:86: in test_its_moved_sentences_are_the_servers
    assert [_text(rule, name) for name in ('SHARED_UNTIL_SWITCHED_MOVED', 'SHARED_IN_EVERY_WORKSPACE_MOVED',
E   AssertionError: assert ['Projects, p...ministrator.'] == ['Projects, p...ministrator.']
E     
E     At index 0 diff: 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this in a workspace.' != 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this in the default workspace.'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_moved_sentences_are_the_servers
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_moved_sentences_are_the_servers
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the stream's copy of SHARED_UNTIL_SWITCHED_MOVED no longer matches the server's sentence word for word.).
- **real_path**: it drives the product's own code (workspace-sharing.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert [_text(rule, name) for name in (...)] == [SHARED_UNTIL_SWITCHED_MOVED, ...]`: the first sentence now ends 'in a workspace.' and not 'in the default workspace.' (the TS-style comment does not matter, because the regex stops at ';').
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
