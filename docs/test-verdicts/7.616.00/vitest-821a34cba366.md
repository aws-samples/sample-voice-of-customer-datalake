---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Agents/Registry/JudgementFableSetting.test.tsx::Use Fable for the judgement seats > says the server's words when the change fails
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Registry/JudgementFableSetting.test.tsx -t '^Use Fable for the judgement seats > says the server'"'"'s words when the change fails$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

A failed change says the card's own words, never the server's. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/Registry/JudgementFableSetting.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Registry/JudgementFableSetting.tsx
@@ -58,1 +58,1 @@
-        <p role="alert" className="text-xs text-danger">{serverReason(save.error) ?? t('registry.judgementFable.failed')}</p>
+        <p role="alert" className="text-xs text-danger">{t('registry.judgementFable.failed')}</p>
```

## Red

```
 ❯ src/pages/Agents/Registry/JudgementFableSetting.test.tsx (3 tests | 1 failed | 2 skipped) 5139ms
   ❯ Use Fable for the judgement seats (3)
     × says the server's words when the change fails 5137ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/Registry/JudgementFableSetting.test.tsx > Use Fable for the judgement seats > says the server's words when the change fails
AssertionError: expected 'The setting could not be saved. Try a…' to be 'the judgement seats\' Fable setting c…' // Object.is equality
Expected: "the judgement seats' Fable setting could not be saved: retry"
Received: "The setting could not be saved. Try again."
 ❯ src/pages/Agents/Registry/JudgementFableSetting.test.tsx:66:71
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/Registry/JudgementFableSetting.test.tsx > Use Fable for the judgement seats > says the server's words when the change fails 115ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Agents/Registry/JudgementFableSetting.test.tsx > Use Fable for the judgement seats > says the server's words when the change fails 112ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/Agents/Registry/JudgementFableSetting.test.tsx > Use Fable for the judgement seats > says the server's words when the change fails 108ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (a failed change says the card's own words, never the server's).
- **real_path**: it drives the product's own code (JudgementFableSetting.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
