---
item: 7.574.00
test: voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_moved_sentences_are_the_servers
digest: c220b3cf9a0d0bf776a97056bdce81602060777a8e5cf17249466251f389e3b8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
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
diff --git a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-sharing.ts
@@ -46,7 +46,7 @@
 /** The two refusals once the deployment has moved into default: they point to default (LOCKSTEP with
  *  lambda/shared/project_request_scope.py `SHARED_UNTIL_SWITCHED_MOVED`, `SHARED_IN_EVERY_WORKSPACE_MOVED`). */
 export const SHARED_UNTIL_SWITCHED_MOVED = 'Projects, people and agents are shared across the deployment until '
-  + 'workspaces are switched on: do this in the default workspace.';
+  + 'workspaces are switched on: do this in a workspace.'; // voc-eval2 break
 export const SHARED_IN_EVERY_WORKSPACE_MOVED = 'People and agents are shared across the deployment until workspaces '
   + 'are switched on: do this in the default workspace.';
 /** Once moved, where pointing to default is a dead end: a workspace itself slugged `default` but not the mark's, or a
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py F             [100%]
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py:88: in test_its_moved_sentences_are_the_servers
E   AssertionError: assert ['Projects, p...ministrator.'] == ['Projects, p...ministrator.']
E     
E     At index 0 diff: 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this in a workspace.' != 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this in the default workspace.'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_its_moved_sentences_are_the_servers
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `workspace-sharing.ts` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py .             [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py .             [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_plan_step_shared_rule.py .             [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test pins one of slice D's rules, the one the break above breaks (the stream's copy of SHARED_UNTIL_SWITCHED_MOVED no longer matches the server's sentence word for word.).
- **real_path**: it drives the product's own code (workspace-sharing.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert [_text(rule, name) for name in (...)] == [SHARED_UNTIL_SWITCHED_MOVED, ...]`: the first sentence now ends 'in a workspace.' and not 'in the default workspace.' (the TS-style comment does not matter, because the regex stops at ';').
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19), for its own evaluator, voc-eval2: 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
