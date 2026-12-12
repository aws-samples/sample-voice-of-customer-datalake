---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-sharing.test.ts::whether a chat run's workspace shares the deployment's data > fails closed when it cannot be told: a read that errors, or no reader
digest: bca8612f548d4548ee2c4ac7696af919570c6fcc06ab2bfa9fa04d0eeb9dd647
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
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

In a workspace that still shares the deployment's data (read from the server once per run, fail closed), a plan step or a direct write that lands in the deployment's shared rows (a project's, an automation's or a flow's create, a participant list and its people) is refused before its card in the server's sentence, and an agent's run, enable or cancel in any workspace; propose_plan names every refused step in step order; the catalogue lists web_search only while web search is on; the guidance says to quote a failed lookup and still propose the plan, and to name every failing condition of the agent route.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.workspace-sharing.test.ts -t '^whether a chat run'"'"'s workspace shares the deployment'"'"'s data > fails closed when it cannot be told: a read that errors, or no reader$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

A failed sharing read lets the run's writes through (read as not shared). (Refitted at train 55 to the code as slice D and its fix left it: the same break of the same rule; the catch now returns the shared `closed` constant (true plus SHARED_SENTENCE) instead of a literal `{ workspaceSharesDeployment: true }`; it is replaced with the not-shared answer.)

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/run.ts
@@ -1,1 +1,1 @@
-    console.warn('Workspace sharing read failed; its deployment writes are refused this run', { error: String(error) });
-    return closed;
+    console.warn('Workspace sharing read failed; its deployment writes are refused this run', { error: String(error) });
+    return { workspaceSharesDeployment: false };
```

## Red

```
   → expected [ [ false ], [ true ] ] to strictly equal [ [ true ], [ true ] ]
 FAIL  src/assistant/runtime/run.workspace-sharing.test.ts > whether a chat run's workspace shares the deployment's data > fails closed when it cannot be told: a read that errors, or no reader
AssertionError: expected [ [ false ], [ true ] ] to strictly equal [ [ true ], [ true ] ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/run.workspace-sharing.test.ts > whether a chat run's workspace shares the deployment's data > fails closed when it cannot be told: a read that errors, or no reader 14ms
Test Files  1 passed (1)
Tests  1 passed | 6 skipped (7)
```

```
✓ src/assistant/runtime/run.workspace-sharing.test.ts > whether a chat run's workspace shares the deployment's data > fails closed when it cannot be told: a read that errors, or no reader 14ms
Test Files  1 passed (1)
Tests  1 passed | 6 skipped (7)
```

```
✓ src/assistant/runtime/run.workspace-sharing.test.ts > whether a chat run's workspace shares the deployment's data > fails closed when it cannot be told: a read that errors, or no reader 14ms
Test Files  1 passed (1)
Tests  1 passed | 6 skipped (7)
```

## Reasons

- **Tests the item.** Fails closed when it cannot be told: a read that errors, or no reader.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a failed sharing read lets the run's writes through (read as not shared)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 045d780a at b9d92a780 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.272.00, taken for voc-eval/187 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
