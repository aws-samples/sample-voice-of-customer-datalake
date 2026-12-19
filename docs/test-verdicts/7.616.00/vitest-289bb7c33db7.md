---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Agents/Registry/JudgementFableSetting.test.tsx::Use Fable for the judgement seats > turns it on at once and says who did and when
digest: b5b4a2aee33576f8a5bff423b5d9acdeb137bdac4a598fb28aef79e316ba0dc0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Registry/JudgementFableSetting.test.tsx -t '^Use Fable for the judgement seats > turns it on at once and says who did and when$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

Who turned it on and when is never said. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/Registry/JudgementFableSetting.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Registry/JudgementFableSetting.tsx
@@ -48,1 +48,1 @@
-      {state.by !== null && state.at !== null ? (
+      {false ? (
```

## Red

```
 ❯ src/pages/Agents/Registry/JudgementFableSetting.test.tsx (3 tests | 1 failed | 2 skipped) 5141ms
   ❯ Use Fable for the judgement seats (3)
     × turns it on at once and says who did and when 5139ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/Registry/JudgementFableSetting.test.tsx > Use Fable for the judgement seats > turns it on at once and says who did and when
TestingLibraryElementError: Unable to find an element with the text: /Turned on by alice/. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ node_modules/@testing-library/dom/dist/query-helpers.js:86:33
 ❯ src/pages/Agents/Registry/JudgementFableSetting.test.tsx:55:25
     55|     expect(await screen.findByText(/Turned on by alice/)).toBeInTheDoc…
     57|     expect(screen.getByRole('switch')).toBeChecked()
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/Registry/JudgementFableSetting.test.tsx > Use Fable for the judgement seats > turns it on at once and says who did and when 144ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Agents/Registry/JudgementFableSetting.test.tsx > Use Fable for the judgement seats > turns it on at once and says who did and when 155ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Agents/Registry/JudgementFableSetting.test.tsx > Use Fable for the judgement seats > turns it on at once and says who did and when 144ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (who turned it on and when is never said).
- **real_path**: it drives the product's own code (JudgementFableSetting.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
