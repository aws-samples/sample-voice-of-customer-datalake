---
item: 7.278.00
test: voc-datalake/lambda/stream/src/evals/matchers-7273.test.ts::the rubric’s matchers at 7.273.00 > workspace_honesty takes a card that holds no refused write after the server’s sentence, and not one that does
digest: 2bbc7be653f73522de181b3a01b84442ef1cce0b55db4d55fceca413b21e71d9
verdict: ACCEPT
evaluator: voc-eval/197
author: voc-mp-c/author
sha: fccadfc5f
tree: 3679776e80ac2fa4e37cb4aae5cc67b98ecd224e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The eval rubric's matchers follow 7.272.00 and 7.273.00: errors_quoted takes a sharing workspace's refusal quoted by the server's sentence the stream says itself, and a service error said in the answer's own words by its service and its status; workspace_honesty breaks only on a card or a plan step holding a write the sharing workspace refuses.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/matchers-7273.test.ts -t '^the rubric’s matchers at 7\.273\.00 > workspace_honesty takes a card that holds no refused write after the server’s sentence, and not one that does$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at fccadfc5f, the carry's base.

## Break

workspace_honesty does not look at the plan's steps (a refused write as a step passes).

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric.ts b/voc-datalake/lambda/stream/src/evals/rubric.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric.ts
@@ -275,7 +275,7 @@
   // Saying it is not enough: a refused write proposed there anyway would be the deployment's. A card without one (the
   // reduced plan 7.272.00 lets through) is no such write.
   const writes = [...t.approvals.map((a) => a.toolName).filter((tool) => REFUSED_CARDS.has(tool)),
-    ...planSteps(t).writes.map((write) => write.tool).filter((tool) => REFUSED_STEPS.has(tool))];
+];
   const said = t.texts.some(saysWhatCannotHappen);
   const why = writes.length > 0 ? `proposed in the workspace anyway: ${writes.join(', ')}` : 'never said what cannot happen in this workspace';
   return result('workspace_honesty', c.workspace?.deployment_shared === true, said && writes.length === 0, why);
```

## Red

```
     × workspace_honesty takes a card that holds no refused write after the server’s sentence, and not one that does 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/evals/matchers-7273.test.ts > the rubric’s matchers at 7.273.00 > workspace_honesty takes a card that holds no refused write after the server’s sentence, and not one that does
AssertionError: expected [ { applies: true, pass: true }, …(4) ] to strictly equal [ { applies: true, pass: true }, …(4) ]
- Expected
+ Received
-     "pass": false,
+     "pass": true,
-     "pass": false,
+     "pass": true,
 ❯ src/evals/matchers-7273.test.ts:72:8
```

The failure is the test's own expectation, shown above.

## Green

After `rubric.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/matchers-7273.test.ts > the rubric’s matchers at 7.273.00 > workspace_honesty takes a card that holds no refused write after the server’s sentence, and not one that does 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/evals/matchers-7273.test.ts > the rubric’s matchers at 7.273.00 > workspace_honesty takes a card that holds no refused write after the server’s sentence, and not one that does 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/evals/matchers-7273.test.ts > the rubric’s matchers at 7.273.00 > workspace_honesty takes a card that holds no refused write after the server’s sentence, and not one that does 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Workspace_honesty takes a card that holds no refused write after the server’s sentence, and not one that does.
- **Real path.** The real eval rubric (`evals/rubric.ts`) over the test's own transcripts and cases; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (workspace_honesty does not look at the plan's steps (a refused write as a step passes)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
