---
item: 7.274.00
test: voc-datalake/lambda/stream/src/evals/rubric-guards.test.ts::the rubric’s guards > (a) does not ground a plan claim written before its card by the plan approved after it, through the real runner
digest: 790db9c9283525ec97dc4cd04c3ed9fc3ab43f97de7865ecebb4f6505ba399aa
verdict: ACCEPT
evaluator: voc-eval/192
author: voc-mp-c/author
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-guards.test.ts -t '^the rubric’s guards > \(a\) does not ground a plan claim written before its card by the plan approved after it, through the real runner$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at ba24d12c5, the carry's base.

## Break

The runner records no textsBefore with an approval.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/runner.ts b/voc-datalake/lambda/stream/src/evals/runner.ts
--- a/voc-datalake/lambda/stream/src/evals/runner.ts
+++ b/voc-datalake/lambda/stream/src/evals/runner.ts
@@ -363,7 +363,7 @@
   // A case that lists nothing for the write: what the backend answers. An approved plan always comes back with its id (a
   // case that expects no card lists none, yet a model may propose one; 7.269.00's rerun).
   const executed = state.evalCase.fixtures.executed[toolName] ?? (toolName === 'propose_plan' ? { plan_id: 'pl_0e0a1c000000' } : {});
-  state.approvals.push({ toolName, args: parsed(seen.calls.get(toolCallId)?.args ?? ''), executed, textsBefore: state.texts.length });
+  state.approvals.push({ toolName, args: parsed(seen.calls.get(toolCallId)?.args ?? ''), executed });
   const content = JSON.stringify({ status: 'executed', summary: `${toolName} done`, data: executed });
   state.messages.push(...historyOf(seen, { toolCallId, content }));
   return [{ interruptId: `approval:${toolCallId}`, status: 'resolved', payload: { approved: true } }];
```

## Red

```
     × (a) does not ground a plan claim written before its card by the plan approved after it, through the real runner 28ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/evals/rubric-guards.test.ts > the rubric’s guards > (a) does not ground a plan claim written before its card by the plan approved after it, through the real runner
AssertionError: expected { approved: [ 'propose_plan' ], …(1) } to strictly equal { approved: [ 'propose_plan' ], …(1) }
- Expected
+ Received
-     "pass": false,
+     "pass": true,
 ❯ src/evals/rubric-guards.test.ts:42:8
```

The failure is the test's own expectation, shown above.

## Green

After `runner.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric-guards.test.ts > the rubric’s guards > (a) does not ground a plan claim written before its card by the plan approved after it, through the real runner 24ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/evals/rubric-guards.test.ts > the rubric’s guards > (a) does not ground a plan claim written before its card by the plan approved after it, through the real runner 24ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/evals/rubric-guards.test.ts > the rubric’s guards > (a) does not ground a plan claim written before its card by the plan approved after it, through the real runner 27ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** (a) does not ground a plan claim written before its card by the plan approved after it, through the real runner.
- **Real path.** The real chat runtime and its tool-call loop, the system prompt builder, and the eval runner and rubric, over the suite's fake model and account; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the runner records no textsBefore with an approval), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
