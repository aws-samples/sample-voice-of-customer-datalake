---
item: 7.248.00
test: voc-datalake/frontend/src/assistant/planProgress/StepResult.choice.test.tsx::a finished choosing step > shows a pick’s parts as written, so a reason cannot pose as a label
digest: 235427eee5e14472cea0aa85e9bb0cc97067bae1544fc7851565c1d2cc812e7c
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/planProgress/StepResult.choice.test.tsx -t '^a finished choosing step > shows a pick’s parts as written, so a reason cannot pose as a label$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

A pick's parts are rendered as markdown.

```diff
diff --git a/voc-datalake/frontend/src/assistant/planProgress/StepResult.tsx b/voc-datalake/frontend/src/assistant/planProgress/StepResult.tsx
--- a/voc-datalake/frontend/src/assistant/planProgress/StepResult.tsx
+++ b/voc-datalake/frontend/src/assistant/planProgress/StepResult.tsx
@@ -64,7 +64,7 @@
         return (
           <div key={name}>
             {label !== undefined && <p className="text-[12px] text-muted" data-testid="plan-step-result-label">{t(label)}</p>}
-            {labelled ? <p className="whitespace-pre-wrap break-words text-[13px] text-text">{text}</p> : <ResultBody text={text} />}
+            <ResultBody text={text} />
           </div>
         )
       })}
```

## Red

```
     × shows a pick’s parts as written, so a reason cannot pose as a label 36ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/assistant/planProgress/StepResult.choice.test.tsx > a finished choosing step > shows a pick’s parts as written, so a reason cannot pose as a label
TestingLibraryElementError: Unable to find an element with the text: **Picked option: tracking**. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ Object.getElementError node_modules/@testing-library/dom/dist/config.js:37:19
 ❯ src/assistant/planProgress/StepResult.choice.test.tsx:22:19
```

The failure is the test's own expectation, shown above.

## Green

After `StepResult.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/planProgress/StepResult.choice.test.tsx > a finished choosing step > shows a pick’s parts as written, so a reason cannot pose as a label 23ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/planProgress/StepResult.choice.test.tsx > a finished choosing step > shows a pick’s parts as written, so a reason cannot pose as a label 24ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/planProgress/StepResult.choice.test.tsx > a finished choosing step > shows a pick’s parts as written, so a reason cannot pose as a label 24ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Shows a pick’s parts as written, so a reason cannot pose as a label.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a pick's parts are rendered as markdown), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
