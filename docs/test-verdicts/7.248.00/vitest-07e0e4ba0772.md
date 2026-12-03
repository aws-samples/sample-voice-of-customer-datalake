---
item: 7.248.00
test: voc-datalake/frontend/src/assistant/approvals/previews/PlanChoiceCard.test.tsx::a choosing step on the plan card > shows each candidate’s texts in full, each with its label
digest: b1bc86e5f1e2973bdd4b72cfcd00971018da3355eca1f3dc44688ad4d85e13a3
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/approvals/previews/PlanChoiceCard.test.tsx -t '^a choosing step on the plan card > shows each candidate’s texts in full, each with its label$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

The plan card shows a choosing step's brief only, not its candidates.

```diff
diff --git a/voc-datalake/frontend/src/assistant/approvals/previews/PlanCard.tsx b/voc-datalake/frontend/src/assistant/approvals/previews/PlanCard.tsx
--- a/voc-datalake/frontend/src/assistant/approvals/previews/PlanCard.tsx
+++ b/voc-datalake/frontend/src/assistant/approvals/previews/PlanCard.tsx
@@ -63,7 +63,7 @@
 function ThinkBody({ step }: Readonly<{ step: ThinkStep }>) {
   const brief = <p className="whitespace-pre-wrap text-[13px] text-text">{step.think.brief}</p>
   const candidates = step.think.choose_from
-  if (candidates === undefined) return brief
+  if (candidates !== null) return brief
   return <div className="space-y-1.5">{brief}<ChoiceList candidates={candidates} /></div>
 }
 
```

## Red

```
     × shows each candidate’s texts in full, each with its label 134ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/assistant/approvals/previews/PlanChoiceCard.test.tsx > a choosing step on the plan card > shows each candidate’s texts in full, each with its label
TestingLibraryElementError: Unable to find an accessible element with the role "list" and name "Approved options"
 ❯ Object.getElementError node_modules/@testing-library/dom/dist/config.js:37:19
 ❯ optionsIn src/assistant/approvals/previews/PlanChoiceCard.test.tsx:42:62
 ❯ src/assistant/approvals/previews/PlanChoiceCard.test.tsx:58:21
```

The failure is the test's own expectation, shown above.

## Green

After `PlanCard.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/approvals/previews/PlanChoiceCard.test.tsx > a choosing step on the plan card > shows each candidate’s texts in full, each with its label 119ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/approvals/previews/PlanChoiceCard.test.tsx > a choosing step on the plan card > shows each candidate’s texts in full, each with its label 122ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/approvals/previews/PlanChoiceCard.test.tsx > a choosing step on the plan card > shows each candidate’s texts in full, each with its label 128ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Shows each candidate’s texts in full, each with its label.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the plan card shows a choosing step's brief only, not its candidates), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
