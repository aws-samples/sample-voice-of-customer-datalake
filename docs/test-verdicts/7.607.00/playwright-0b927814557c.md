---
item: 7.607.00
test: voc-datalake/frontend/e2e/tests/registry-effort.spec.ts::the Registry: a role card says its effort > a card naming an effort says it beside its model; one naming none says nothing
digest: aca3a00bbb7a9cb44502e6cf4d2a001967c98e807a5836ed434af4da28f51f5b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/registry-effort.spec.ts -g '(^| )the Registry: a role card says its effort a card naming an effort says it beside its model; one naming none says nothing$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The card's effort reader drops the 'high' level, so the Run coordinator's card (naming high) reads as naming none and says no effort. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
+++ b/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
@@ -88,1 +88,1 @@
-  effort: z.enum(['low', 'medium', 'high', 'xhigh', 'max']).nullable().catch(null),
+  effort: z.enum(['low', 'medium', 'xhigh', 'max']).nullable().catch(null),  // voc-eval2 break
```

## Red

```
[1/1] [admin] › tests/registry-effort.spec.ts:31:3 › the Registry: a role card says its effort › a card naming an effort says it beside its model; one naming none says nothing
  1) [admin] › tests/registry-effort.spec.ts:31:3 › the Registry: a role card says its effort › a card naming an effort says it beside its model; one naming none says nothing 
    Error: registry-effort-01-line: <e2e-out>/screens/admin-dark-registry-effort-01-line.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toContainText(expected) failed",
    + ]
  1 failed
    [admin] › tests/registry-effort.spec.ts:31:3 › the Registry: a role card says its effort › a card naming an effort says it beside its model; one naming none says nothing 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/registry-effort.spec.ts:31:3 › the Registry: a role card says its effort › a card naming an effort says it beside its model; one naming none says nothing
  1 passed (4.1s)
```

```
[1/1] [admin] › tests/registry-effort.spec.ts:31:3 › the Registry: a role card says its effort › a card naming an effort says it beside its model; one naming none says nothing
  1 passed (4.1s)
```

```
[1/1] [admin] › tests/registry-effort.spec.ts:31:3 › the Registry: a role card says its effort › a card naming an effort says it beside its model; one naming none says nothing
  1 passed (4.1s)
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan)'s rules, the one the break above breaks (the card's effort reader drops the 'high' level, so the Run coordinator's card (naming high) reads as naming none and says no effort).
- **real_path**: it drives the product's own code (engineeringRegistryApi.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: await expect(card(roles, 'Run coordinator')).toContainText('high effort')
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
