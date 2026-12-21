---
item: 7.615.00
test: voc-datalake/lib/stacks/engineering-kiro-session-policy.test.ts::only a Kiro session reads the Kiro key > denies every read of the key's parameter, prefixed or not, and no other parameter
digest: fd2b4bf8678225688f751778870e0ff54d63a55192d984621ac988a397a6970a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-kiro-session-policy.test.ts -t '^only a Kiro session reads the Kiro key > denies every read of the key'"'"'s parameter, prefixed or not, and no other parameter$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The native sessions' policy allows the key's read instead of denying it (my pre-judge's break of slice C, j1). In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/native_session_policy.json
+++ b/voc-datalake/lambda/engineering/runtime/native_session_policy.json
@@ -12,1 +12,1 @@
-      "Effect": "Deny",
+      "Effect": "Allow",
```

## Red

```
 ❯ lib/stacks/engineering-kiro-session-policy.test.ts (4 tests | 1 failed | 3 skipped) 8ms
   ❯ only a Kiro session reads the Kiro key (4)
     × denies every read of the key's parameter, prefixed or not, and no other parameter 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/engineering-kiro-session-policy.test.ts > only a Kiro session reads the Kiro key > denies every read of the key's parameter, prefixed or not, and no other parameter
AssertionError: expected [ 'Allow', …(3) ] to strictly equal [ 'Deny', …(3) ]
- Expected
+ Received
-   "Deny",
+   "Allow",
-     false,
-     false,
-     false,
-     false,
+     true,
+     true,
+     true,
+     true,
-     false,
-     false,
-     false,
-     false,
+     true,
+     true,
+     true,
+     true,
 ❯ lib/stacks/engineering-kiro-session-policy.test.ts:133:52
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-kiro-session-policy.test.ts > only a Kiro session reads the Kiro key > denies every read of the key's parameter, prefixed or not, and no other parameter 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/engineering-kiro-session-policy.test.ts > only a Kiro session reads the Kiro key > denies every read of the key's parameter, prefixed or not, and no other parameter 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ lib/stacks/engineering-kiro-session-policy.test.ts > only a Kiro session reads the Kiro key > denies every read of the key's parameter, prefixed or not, and no other parameter 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the native sessions' policy allows the key's read instead of denying it (my pre-judge's break of slice C, j1)).
- **real_path**: it drives the product's own code (native_session_policy.json) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
