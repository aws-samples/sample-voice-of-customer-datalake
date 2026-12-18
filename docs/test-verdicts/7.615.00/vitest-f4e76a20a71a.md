---
item: 7.615.00
test: voc-datalake/lib/stacks/api-engineering-kiro-key.test.ts::the Kiro API key's store (the agents API) > may put and delete the one parameter, encrypting through SSM for it alone, in a policy only the agents API attaches
digest: 22bf8f006c1cb91431b7db23a6b3ebcf41bc760ac4ca6d24d326d4cdd5f7be2b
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-engineering-kiro-key.test.ts -t '^the Kiro API key'"'"'s store \(the agents API\) > may put and delete the one parameter, encrypting through SSM for it alone, in a policy only the agents API attaches$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

My pre-judge's break g7615a#p1. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-kiro.ts
+++ b/voc-datalake/lib/stacks/engineering-kiro.ts
@@ -89,1 +89,1 @@
-    sid: 'KiroApiKeyWrites', actions: ['ssm:PutParameter', 'ssm:DeleteParameter'], resources: [parameterArn],
+    sid: 'KiroApiKeyWrites', actions: ['ssm:PutParameter', 'ssm:DeleteParameter', 'ssm:GetParameter'], resources: [parameterArn],
```

## Red

```
 ❯ lib/stacks/api-engineering-kiro-key.test.ts (3 tests | 1 failed | 2 skipped) 1497ms
   ❯ the Kiro API key's store (the agents API) (3)
     × may put and delete the one parameter, encrypting through SSM for it alone, in a policy only the agents API attaches 1484ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/api-engineering-kiro-key.test.ts > the Kiro API key's store (the agents API) > may put and delete the one parameter, encrypting through SSM for it alone, in a policy only the agents API attaches
AssertionError: expected [ [ 'ssm:PutParameter', …(2) ], …(5) ] to strictly equal [ [ 'ssm:PutParameter', …(1) ], …(5) ]
- Expected
+ Received
+     "ssm:GetParameter",
 ❯ lib/stacks/api-engineering-kiro-key.test.ts:53:92
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/api-engineering-kiro-key.test.ts > the Kiro API key's store (the agents API) > may put and delete the one parameter, encrypting through SSM for it alone, in a policy only the agents API attaches 1242ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-engineering-kiro-key.test.ts > the Kiro API key's store (the agents API) > may put and delete the one parameter, encrypting through SSM for it alone, in a policy only the agents API attaches 1245ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ lib/stacks/api-engineering-kiro-key.test.ts > the Kiro API key's store (the agents API) > may put and delete the one parameter, encrypting through SSM for it alone, in a policy only the agents API attaches 1270ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (my pre-judge's break g7615a#p1).
- **real_path**: it drives the product's own code (engineering-kiro.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
