---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Settings/EngineeringAgentsTab.test.tsx::the roles' models > tells no key from a key not listed yet from a listing without the role's models (O6, 12-18)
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/EngineeringAgentsTab.test.tsx -t '^the roles'"'"' models > tells no key from a key not listed yet from a listing without the role'"'"'s models \(O6, 12-18\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

A role with no key stored is told the key does not list its models. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/EngineeringAgentsTab.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/EngineeringAgentsTab.tsx
@@ -41,1 +41,1 @@
-  if (!kiro.key_set) return 'agentsTab.kiroNoKey'
+  if (false) return 'agentsTab.kiroNoKey'
```

## Red

```
 ❯ src/pages/Settings/EngineeringAgentsTab.test.tsx (5 tests | 1 failed | 4 skipped) 114ms
   ❯ the roles' models (4)
     × tells no key from a key not listed yet from a listing without the role's models (O6, 12-18) 112ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/EngineeringAgentsTab.test.tsx > the roles' models > tells no key from a key not listed yet from a listing without the role's models (O6, 12-18)
AssertionError: expected [ …(3) ] to strictly equal [ …(3) ]
- Expected
+ Received
-   "On Kiro: no Kiro key is stored, so it runs on the native harness",
+   "On Kiro: this key's models haven't been listed yet, so it runs on the native harness",
 ❯ src/pages/Settings/EngineeringAgentsTab.test.tsx:106:31
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/EngineeringAgentsTab.test.tsx > the roles' models > tells no key from a key not listed yet from a listing without the role's models (O6, 12-18) 104ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/Settings/EngineeringAgentsTab.test.tsx > the roles' models > tells no key from a key not listed yet from a listing without the role's models (O6, 12-18) 106ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/Settings/EngineeringAgentsTab.test.tsx > the roles' models > tells no key from a key not listed yet from a listing without the role's models (O6, 12-18) 105ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (a role with no key stored is told the key does not list its models).
- **real_path**: it drives the product's own code (EngineeringAgentsTab.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
