---
item: 7.615.00
test: voc-datalake/frontend/src/pages/Settings/KiroKeyCard.test.tsx::the Kiro CLI card > says the server's words when a refresh is refused
digest: d16bc0ad9f4e23439138f6c512a386f10b7012c19a8d58cffd5b5a1cb95b463f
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/KiroKeyCard.test.tsx -t '^the Kiro CLI card > says the server'"'"'s words when a refresh is refused$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

A refused refresh says the card's own words, never the server's. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Settings/KiroKeyCard.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/KiroKeyCard.tsx
@@ -81,1 +81,1 @@
-        <p role="alert" className="text-xs text-danger">{serverReason(refresh.error) ?? t('kiroCard.refreshFailed')}</p>
+        <p role="alert" className="text-xs text-danger">{t('kiroCard.refreshFailed')}</p>
```

## Red

```
 ❯ src/pages/Settings/KiroKeyCard.test.tsx (10 tests | 1 failed | 9 skipped) 5142ms
   ❯ the Kiro CLI card (10)
     × says the server's words when a refresh is refused 5140ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > says the server's words when a refresh is refused
AssertionError: expected 'The models could not be listed. Try a…' to be 'The models were not listed: no role r…' // Object.is equality
Expected: "The models were not listed: no role runs on Kiro in this deployment."
Received: "The models could not be listed. Try again."
 ❯ src/pages/Settings/KiroKeyCard.test.tsx:130:71
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > says the server's words when a refresh is refused 136ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > says the server's words when a refresh is refused 153ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/pages/Settings/KiroKeyCard.test.tsx > the Kiro CLI card > says the server's words when a refresh is refused 128ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (a refused refresh says the card's own words, never the server's).
- **real_path**: it drives the product's own code (KiroKeyCard.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toBe` gets the card's own line.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
