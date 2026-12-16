---
item: 7.607.00
test: voc-datalake/frontend/e2e/tests/registry-model-choices.spec.ts::the Registry: a role's model choices follow its harness > a role on Kiro is offered GPT 5.6 and no Fable; a native one neither
digest: 4d968311aafbb4f4e9bb8a5f1eefd38b2373f114a9138923275e728e08edfae4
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/registry-model-choices.spec.ts -g '(^| )the Registry: a role'"'"'s model choices follow its harness a role on Kiro is offered GPT 5\.6 and no Fable; a native one neither$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A role on Kiro is denied the GPT 5.6 choices as if it also ran natively, so the Kiro-only GPT 5.6 is no longer offered on Kiro. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/modelChoice.ts
+++ b/voc-datalake/frontend/src/pages/Agents/modelChoice.ts
@@ -101,1 +101,1 @@
-  const other = new Set<NamedModelChoice>({ native: KIRO_ONLY, kiro: NATIVE_ONLY, any: [], mixed: MIXED_REFUSED }[harness])
+  const other = new Set<NamedModelChoice>({ native: KIRO_ONLY, kiro: MIXED_REFUSED, any: [], mixed: MIXED_REFUSED }[harness])  // voc-eval2 break
```

## Red

```
[1/1] [admin] › tests/registry-model-choices.spec.ts:31:3 › the Registry: a role's model choices follow its harness › a role on Kiro is offered GPT 5.6 and no Fable; a native one neither
  1) [admin] › tests/registry-model-choices.spec.ts:31:3 › the Registry: a role's model choices follow its harness › a role on Kiro is offered GPT 5.6 and no Fable; a native one neither 
    Error: registry-model-choices-01-kiro: <e2e-out>/screens/admin-dark-registry-model-choices-01-kiro.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(received).toContain(expected) // indexOf",
    + ]
  1 failed
    [admin] › tests/registry-model-choices.spec.ts:31:3 › the Registry: a role's model choices follow its harness › a role on Kiro is offered GPT 5.6 and no Fable; a native one neither 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/registry-model-choices.spec.ts:31:3 › the Registry: a role's model choices follow its harness › a role on Kiro is offered GPT 5.6 and no Fable; a native one neither
  1 passed (7.3s)
```

```
[1/1] [admin] › tests/registry-model-choices.spec.ts:31:3 › the Registry: a role's model choices follow its harness › a role on Kiro is offered GPT 5.6 and no Fable; a native one neither
  1 passed (7.2s)
```

```
[1/1] [admin] › tests/registry-model-choices.spec.ts:31:3 › the Registry: a role's model choices follow its harness › a role on Kiro is offered GPT 5.6 and no Fable; a native one neither
  1 passed (7.2s)
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan)'s rules, the one the break above breaks (a role on Kiro is denied the GPT 5.6 choices as if it also ran natively, so the Kiro-only GPT 5.6 is no longer offered on Kiro).
- **real_path**: it drives the product's own code (modelChoice.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(kiro).toContain('GPT 5.6 Sol (Kiro only)')
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
