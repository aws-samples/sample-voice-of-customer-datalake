---
item: 7.274.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-notice.test.ts::a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card
digest: 83a338e2fbe68ed497e5e1c4d399052fecd03a8ab65a083a48ca3b99564295ed
verdict: ACCEPT
evaluator: voc-eval/192
author: voc-mp-e/carried-by-voc-lead
sha: ba24d12c5
tree: 8faf90386c3cb16adfcca527f650e177239a9d2b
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

The stream says the notice on every refusal of the run, not once.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts b/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
--- a/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/tool-calls.ts
@@ -121,7 +121,7 @@
  * the server's sentence as it stands (`SHARED_UNTIL_SWITCHED`, LOCKSTEP with the server's).
  */
 function noticeWorkspaceRefusal(c: CallContext, refusal: string): void {
-  if (c.ctx.workspaceSharesDeployment !== true || !refusal.includes(SHARED_UNTIL_SWITCHED) || NOTICED.has(c.ctx)) return;
+  if (c.ctx.workspaceSharesDeployment !== true || !refusal.includes(SHARED_UNTIL_SWITCHED)) return;
   NOTICED.add(c.ctx);
   const id = randomUUID();
   c.emitter.emit(events.textStart(id));
```

## Red

```
     × says it once in a run whose model proposes the refused plan twice before a card 34ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card
AssertionError: expected [ …(2) ] to strictly equal [ Array(1) ]
- Expected
+ Received
+   "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace.",
 ❯ src/assistant/runtime/run.workspace-notice.test.ts:68:82
```

The failure is the test's own expectation, shown above.

## Green

After `tool-calls.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card 28ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card 28ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/runtime/run.workspace-notice.test.ts > a plan refused for a workspace that shares the deployment's data > says it once in a run whose model proposes the refused plan twice before a card 29ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Says it once in a run whose model proposes the refused plan twice before a card.
- **Real path.** The real chat runtime and its tool-call loop, the system prompt builder, and the eval runner and rubric, over the suite's fake model and account; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the stream says the notice on every refusal of the run, not once), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
