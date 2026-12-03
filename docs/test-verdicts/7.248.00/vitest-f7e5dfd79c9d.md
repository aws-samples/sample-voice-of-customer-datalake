---
item: 7.248.00
test: voc-datalake/lambda/stream/src/plan-step/choose-step.test.ts::a choosing step > offers the candidates by id as an enum, and shows each in the prompt
digest: 5dc8846f7083a94fff91d12bdae22b35c933f7fd6656c70cea5ee4480f31216c
verdict: ACCEPT
evaluator: voc-eval/159
author: voc-mp-e/author
sha: 4f8698fd3
tree: 0705a65def8d80265356c0a07c035b422df1b01f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan can let one step pick among options the user approved: a choosing step (a think step with `choose_from`, 2-8 candidates with distinct ids, each an approved feature idea or persona instructions with no placeholder) reads the feedback and picks one with `choose_candidate` (an enum of the ids); it outputs the candidate's approved text, its id and the model's reason, and a pick outside the list, an edited text or no pick fails it for good; its text fills only the one field it was written for, whole; the conductor checks the pick again and stores the approved text as written; the plan card shows every candidate in full and the finished step labels the pick, its text and the reason, each as written.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/choose-step.test.ts -t '^a choosing step > offers the candidates by id as an enum, and shows each in the prompt$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

The pick tool takes any string, not an enum of the ids.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/choose.ts b/voc-datalake/lambda/stream/src/plan-step/choose.ts
--- a/voc-datalake/lambda/stream/src/plan-step/choose.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/choose.ts
@@ -23,7 +23,7 @@
 export function chooseTool(candidates: readonly Candidate[]): Tool {
   const purpose = 'Pick the one approved option the evidence supports best. Call it once, when you have read enough.';
   return toolSpec(CHOOSE_TOOL, purpose, {
-    candidate: { type: 'string', enum: candidates.map((candidate) => candidate.id), description: 'The id of the option you pick.' },
+    candidate: { type: 'string', description: 'The id of the option you pick.' },
     reason: { type: 'string', description: 'One sentence: the evidence for this option.' },
   }, ['candidate', 'reason']);
 }
```

## Red

```
     × offers the candidates by id as an enum, and shows each in the prompt 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/plan-step/choose-step.test.ts > a choosing step > offers the candidates by id as an enum, and shows each in the prompt
AssertionError: expected undefined to strictly equal [ 'refunds', 'tracking' ]
- Expected:
+ Received:
 ❯ src/plan-step/choose-step.test.ts:83:47
```

The failure is the test's own expectation, shown above.

## Green

After `choose.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/plan-step/choose-step.test.ts > a choosing step > offers the candidates by id as an enum, and shows each in the prompt 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/plan-step/choose-step.test.ts > a choosing step > offers the candidates by id as an enum, and shows each in the prompt 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/plan-step/choose-step.test.ts > a choosing step > offers the candidates by id as an enum, and shows each in the prompt 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Offers the candidates by id as an enum, and shows each in the prompt.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the pick tool takes any string, not an enum of the ids), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
