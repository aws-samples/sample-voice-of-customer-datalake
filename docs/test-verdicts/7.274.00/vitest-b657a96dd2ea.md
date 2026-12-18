---
item: 7.274.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-notice.test.ts::a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card
digest: b53bfc47c208cb9bf0392a65f7316de2601d14f593e94e4e231776700a239e31
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/carried-by-voc-lead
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

Review follow-ups with no behaviour change: the stream says a workspace's refusal once a run even when the model proposes the refused plan twice; the eval rubric does not ground a plan claim written before its card by a plan approved after it, and does not take a store answer without the iOS app as package_asked_first's lookup; the agent writes, the shared writes and the notice each come from one list.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.workspace-notice.test.ts -t '^a plan refused for a workspace that shares the deployment'"'"'s data > says it once in a run whose model proposes the refused plan twice before a card$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at ba24d12c5, the carry's base.

## Break

The stream says the notice on every refusal of the run, not once. (Refitted at train 55 to the code as slice D and its fix left it: the same break of the same rule; the SHARED_UNTIL_SWITCHED test left this guard for a SHARED_SENTENCES lookup on the next lines, so only the `|| NOTICED.has(c.ctx)` once-per-run check is removed.)

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
@@ -126,1 +126,1 @@
-  if (c.ctx.workspaceSharesDeployment !== true || NOTICED.has(c.ctx)) return;
+  if (c.ctx.workspaceSharesDeployment !== true) return;
```

## Red

```
 ❯ src/assistant/runtime/run.workspace-notice.test.ts (6 tests | 1 failed | 5 skipped) 30ms
   ❯ a plan refused for a workspace that shares the deployment's data (4)
     × says it once in a run whose model proposes the refused plan twice before a card 29ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card
AssertionError: expected [ …(2) ] to strictly equal [ Array(1) ]
- Expected
+ Received
+   "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace.",
 ❯ src/assistant/runtime/run.workspace-notice.test.ts:76:82
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card 25ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card 25ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card 27ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Says it once in a run whose model proposes the refused plan twice before a card.
- **Real path.** The real chat runtime and its tool-call loop, the system prompt builder, and the eval runner and rubric, over the suite's fake model and account; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the stream says the notice on every refusal of the run, not once), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.274.00, taken for voc-eval/192 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
