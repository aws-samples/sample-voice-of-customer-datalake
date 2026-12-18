---
item: 7.615.00
test: voc-datalake/frontend/src/pages/Agents/ReadinessChecks.kiro.test.tsx::the Kiro check, by its name > is "Kiro CLI"
digest: cfed4d9f2e435bada3198acbe72775117d1e22c4d175ba31e1fcfbed549c3518
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/ReadinessChecks.kiro.test.tsx -t '^the Kiro check, by its name > is "Kiro CLI"$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A check is named by its id, not its label (the item's own change, "Kiro harness" to "Kiro CLI", is the locales' text, which the gate counts as no product code; this is the product code that names it). In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/ReadinessChecks.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/ReadinessChecks.tsx
@@ -61,1 +61,1 @@
-          <span className="break-words [overflow-wrap:anywhere]">{t(`readiness.check.${check.id}`, { defaultValue: check.id })}</span>
+          <span className="break-words [overflow-wrap:anywhere]">{check.id}</span>
```

## Red

```
 ❯ src/pages/Agents/ReadinessChecks.kiro.test.tsx (1 test | 1 failed) 32ms
   ❯ the Kiro check, by its name (1)
     × is "Kiro CLI" 31ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Agents/ReadinessChecks.kiro.test.tsx > the Kiro check, by its name > is "Kiro CLI"
AssertionError: expected [ undefined, null ] to strictly equal [ 'Kiro CLI', null ]
- Expected
+ Received
-   "Kiro CLI",
+   undefined,
 ❯ src/pages/Agents/ReadinessChecks.kiro.test.tsx:14:95
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Agents/ReadinessChecks.kiro.test.tsx > the Kiro check, by its name > is "Kiro CLI" 28ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ src/pages/Agents/ReadinessChecks.kiro.test.tsx > the Kiro check, by its name > is "Kiro CLI" 28ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ src/pages/Agents/ReadinessChecks.kiro.test.tsx > the Kiro check, by its name > is "Kiro CLI" 29ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a check is named by its id, not its label (the item's own change, "Kiro harness" to "Kiro CLI", is the locales' text, which the gate counts as no product code; this is the product code that names it)).
- **real_path**: it drives the product's own code (ReadinessChecks.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toStrictEqual` gets `[undefined, null]`: no "Kiro CLI".
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
