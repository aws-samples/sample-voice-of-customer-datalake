---
item: 7.615.00
test: voc-datalake/frontend/src/pages/Settings/KiroKeyCard.test.tsx::the Kiro CLI card > refreshes the models and reads the state again, which then says a listing is under way
digest: aa24972e7516b217391a0ee035d36f473621f7a3303bc886e6ba00d8f68f39cd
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/KiroKeyCard.test.tsx -t '^the Kiro CLI card > refreshes the models and reads the state again, which then says a listing is under way$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

My pre-judge's break g615d2b2#u2. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/KiroKeyCard.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/KiroKeyCard.tsx
@@ -75,1 +75,1 @@
-      <button type="button" className="btn btn-secondary btn-sm" disabled={state.under_way || refresh.isPending}
+      <button type="button" className="btn btn-secondary btn-sm" disabled={refresh.isPending}
```

## Red

```
 ❯ src/pages/Settings/KiroKeyCard.test.tsx (11 tests | 1 failed | 10 skipped) 170ms
   ❯ the Kiro CLI card (11)
     × refreshes the models and reads the state again, which then says a listing is under way 167ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > refreshes the models and reads the state again, which then says a listing is under way
Error: expect(element).toBeDisabled()
Received element is not disabled:
 ❯ src/pages/Settings/KiroKeyCard.test.tsx:121:68
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > refreshes the models and reads the state again, which then says a listing is under way 154ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > refreshes the models and reads the state again, which then says a listing is under way 149ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > refreshes the models and reads the state again, which then says a listing is under way 165ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (my pre-judge's break g615d2b2#u2).
- **real_path**: it drives the product's own code (KiroKeyCard.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
