---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-notice.test.ts::a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card
digest: b53bfc47c208cb9bf0392a65f7316de2601d14f593e94e4e231776700a239e31
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/b4wland
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace that still shares the deployment's data, the stream itself tells the user the server's sentence once per run when a write is refused for it, and a later card carries the same notice; nothing of the kind is said where the workspace has its own data. The chat's agent reads (list_agents, list_agent_runs, get_agent_run) read the agents API's listings as it answers them, under `items`.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.workspace-notice.test.ts -t '^a plan refused for a workspace that shares the deployment'"'"'s data > says nothing of the kind in a workspace with its own data, where the full plan is its card$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

Every card carries the notice, in a workspace with its own data too. (Refitted at train 55 to the code as slice D and its fix left it: the same break of the same rule; cardSummary now takes the sentence from NOTICED and SHARED_UNTIL_SWITCHED is not imported, so a run with no notice falls back to SHARED_SENTENCES[0], which is SHARED_UNTIL_SWITCHED and already imported.)

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
@@ -139,1 +139,1 @@
-  return sentence === undefined ? summary : `${sentence} ${summary ?? tool.summarize(args)}`;
+  return `${sentence ?? SHARED_SENTENCES[0]} ${summary ?? tool.summarize(args)}`;
```

## Red

```
 ❯ src/assistant/runtime/run.workspace-notice.test.ts (6 tests | 1 failed | 5 skipped) 26ms
   ❯ a plan refused for a workspace that shares the deployment's data (4)
     × says nothing of the kind in a workspace with its own data, where the full plan is its card 25ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card
AssertionError: expected true to be false // Object.is equality
- Expected
+ Received
- false
+ true
 ❯ src/assistant/runtime/run.workspace-notice.test.ts:93:78
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card 22ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card 21ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says nothing of the kind in a workspace with its own data, where the full plan is its card 22ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Says nothing of the kind in a workspace with its own data, where the full plan is its card.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop, `runtime/tool-calls.ts`), propose_plan and the agent read tools (`tools/server/agents.ts`), over the suite's fake model, toolset and API answers shaped as the agents API answers; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (every card carries the notice, in a workspace with its own data too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.272.00, taken for voc-eval/192 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
