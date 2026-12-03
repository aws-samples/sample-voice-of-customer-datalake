---
item: 7.248.00
test: voc-datalake/lambda/stream/src/assistant/plan/choice-rules.test.ts::choosing steps > keep the choice output for a choosing step, so no analysis text is shown as a pick
digest: 17148ab1f38340e775120f71f5623e2ee9f026ee5ec18d14202e9452351f1d1a
verdict: ACCEPT
evaluator: voc-eval/159
author: voc-mp-e/author
sha: 4f8698fd3
tree: 803fa8e8845aba09139fd1d553c0a14dfc71f7e0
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/choice-rules.test.ts -t '^choosing steps > keep the choice output for a choosing step, so no analysis text is shown as a pick$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

Any step may produce `choice`.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/choice-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/choice-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/choice-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/choice-rules.ts
@@ -45,7 +45,7 @@
 
 /** The errors of a choosing step's own definition; for any other step, only that it may not produce `choice`. */
 export function choiceStepErrors(step: PlanStep): ChoiceError[] {
-  if (!isChoosing(step)) return (step.produces ?? []).includes('choice') ? [{ step: step.id, field: 'produces', message: 'only a choosing step produces choice' }] : [];
+  if (!isChoosing(step)) return [];
   const candidates = step.think.choose_from;
   const repeated = duplicateIds(candidates.map((candidate) => candidate.id))
     .map((id) => ({ step: step.id, field: 'think.choose_from', message: `candidate id ${id} is used more than once` }));
```

## Red

```
     × keep the choice output for a choosing step, so no analysis text is shown as a pick 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/assistant/plan/choice-rules.test.ts > choosing steps > keep the choice output for a choosing step, so no analysis text is shown as a pick
AssertionError: expected [ { step: 's3', …(2) } ] to deep equally contain { step: 's2', field: 'produces', …(1) }
- Expected:
+ Received:
 ❯ src/assistant/plan/choice-rules.test.ts:92:70
```

The failure is the test's own expectation, shown above.

## Green

After `choice-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/choice-rules.test.ts > choosing steps > keep the choice output for a choosing step, so no analysis text is shown as a pick 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/assistant/plan/choice-rules.test.ts > choosing steps > keep the choice output for a choosing step, so no analysis text is shown as a pick 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/assistant/plan/choice-rules.test.ts > choosing steps > keep the choice output for a choosing step, so no analysis text is shown as a pick 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** Keep the choice output for a choosing step, so no analysis text is shown as a pick.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (any step may produce `choice`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
