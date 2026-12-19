---
item: 7.616.00
test: voc-datalake/frontend/e2e/tests/judgement-fable-setting.spec.ts::Fable for the judgement seats > off by default; on, a seat runs Fable 5.2 at aws_review and keeps Opus 5.5 with why elsewhere
digest: 246f6e5ac943c6e555686c0545ae2f31fe7a95788dcd17d3b914b00218c15c35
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/judgement-fable-setting.spec.ts -g '(^| )Fable for the judgement seats off by default; on, a seat runs Fable 5\.2 at aws_review and keeps Opus 5\.5 with why elsewhere$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

Each seat's line says the opposite of whether the setting applies there. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/Registry/JudgementFableSetting.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Registry/JudgementFableSetting.tsx
@@ -24,2 +24,2 @@
-    ? t(runs, { model: shown.model ?? '' })
-    : t('registry.judgementFable.seatKeeps', { reason: shown.reason ?? '' })
+    ? t('registry.judgementFable.seatKeeps', { reason: shown.reason ?? '' })
+    : t(runs, { model: shown.model ?? '' })
```

## Red

```
[1/1] [admin] › tests/judgement-fable-setting.spec.ts:50:3 › Fable for the judgement seats › off by default; on, a seat runs Fable 5.2 at aws_review and keeps Opus 5.5 with why elsewhere
  1) [admin] › tests/judgement-fable-setting.spec.ts:50:3 › Fable for the judgement seats › off by default; on, a seat runs Fable 5.2 at aws_review and keeps Opus 5.5 with why elsewhere 
    Error: judgement-fable-02-on-inherit: <e2e-out>/screens/admin-dark-judgement-fable-02-on-inherit.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toContainText(expected) failed",
    + ]
  1 failed
    [admin] › tests/judgement-fable-setting.spec.ts:50:3 › Fable for the judgement seats › off by default; on, a seat runs Fable 5.2 at aws_review and keeps Opus 5.5 with why elsewhere 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/judgement-fable-setting.spec.ts:50:3 › Fable for the judgement seats › off by default; on, a seat runs Fable 5.2 at aws_review and keeps Opus 5.5 with why elsewhere
  1 passed (8.0s)
```

```
[1/1] [admin] › tests/judgement-fable-setting.spec.ts:50:3 › Fable for the judgement seats › off by default; on, a seat runs Fable 5.2 at aws_review and keeps Opus 5.5 with why elsewhere
  1 passed (8.1s)
```

```
[1/1] [admin] › tests/judgement-fable-setting.spec.ts:50:3 › Fable for the judgement seats › off by default; on, a seat runs Fable 5.2 at aws_review and keeps Opus 5.5 with why elsewhere
  1 passed (8.7s)
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (each seat's line says the opposite of whether the setting applies there).
- **real_path**: it drives the product's own code (JudgementFableSetting.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
