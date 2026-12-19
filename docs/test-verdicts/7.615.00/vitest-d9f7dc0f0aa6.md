---
item: 7.615.00
test: voc-datalake/frontend/src/pages/Settings/EngineeringAgentsTab.test.tsx::the roles' models > says each role's Kiro main and backup under the key's listing, or that it stays native (7.615.00)
digest: 39e9c7bf98b92b640cbc8e1ec29b254181af0578929265f42b9b26dd819639a8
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/EngineeringAgentsTab.test.tsx -t '^the roles'"'"' models > says each role'"'"'s Kiro main and backup under the key'"'"'s listing, or that it stays native \(7\.615\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

My pre-judge's break g615d2c#t1. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/EngineeringAgentsTab.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/EngineeringAgentsTab.tsx
@@ -53,1 +53,1 @@
-      {kiro.backup === null ? t('agentsTab.kiroMainOnly', { main: kiro.main }) : t('agentsTab.kiroPick', { main: kiro.main, backup: kiro.backup })}
+      {t('agentsTab.kiroPick', { main: kiro.main, backup: kiro.backup })}
```

## Red

```
 ❯ src/pages/Settings/EngineeringAgentsTab.test.tsx (5 tests | 1 failed | 4 skipped) 115ms
   ❯ the roles' models (4)
     × says each role's Kiro main and backup under the key's listing, or that it stays native (7.615.00) 113ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/EngineeringAgentsTab.test.tsx > the roles' models > says each role's Kiro main and backup under the key's listing, or that it stays native (7.615.00)
AssertionError: expected [ …(3) ] to strictly equal [ …(3) ]
- Expected
+ Received
-   "On Kiro: claude-haiku-5.5 (its backup is not listed)",
+   "On Kiro: claude-haiku-5.5, backup ",
 ❯ src/pages/Settings/EngineeringAgentsTab.test.tsx:91:31
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/EngineeringAgentsTab.test.tsx > the roles' models > says each role's Kiro main and backup under the key's listing, or that it stays native (7.615.00) 124ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/Settings/EngineeringAgentsTab.test.tsx > the roles' models > says each role's Kiro main and backup under the key's listing, or that it stays native (7.615.00) 120ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/Settings/EngineeringAgentsTab.test.tsx > the roles' models > says each role's Kiro main and backup under the key's listing, or that it stays native (7.615.00) 118ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (my pre-judge's break g615d2c#t1).
- **real_path**: it drives the product's own code (EngineeringAgentsTab.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
