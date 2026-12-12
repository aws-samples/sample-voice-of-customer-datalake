---
item: 7.274.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-notice.test.ts::a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card
digest: cca7373e0dddeb5c2de36d98e04bbd6b990e39e3ea49b61ae49b8b6f7f4bd250
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/carried-by-voc-lead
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
@@ -1,1 +1,1 @@
-  if (c.ctx.workspaceSharesDeployment !== true || NOTICED.has(c.ctx)) return;
+  if (c.ctx.workspaceSharesDeployment !== true) return;
```

## Red

```
   → expected [ …(2) ] to strictly equal [ Array(1) ]
 FAIL  src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card
AssertionError: expected [ …(2) ] to strictly equal [ Array(1) ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card 26ms
Test Files  1 passed (1)
Tests  1 passed | 5 skipped (6)
```

```
✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card 26ms
Test Files  1 passed (1)
Tests  1 passed | 5 skipped (6)
```

```
✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card 26ms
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
- **Judged again** by voc-eval2/1 on tree 045d780a at b9d92a780 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.274.00, taken for voc-eval/192 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
