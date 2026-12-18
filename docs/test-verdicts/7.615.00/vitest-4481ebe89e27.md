---
item: 7.615.00
test: voc-datalake/lib/stacks/hard-cap-guard.test.ts::an issue's trusted triage rows in voc-agents (7.50.00) > lets the engineering runtime write voc-agents only there and its Kiro listings, create-only (PutItem), and nothing else of it
digest: 9312a948b25ae444b1efd3435d6e975048269ce3dc34df2d5b549ddadaced266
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/hard-cap-guard.test.ts -t '^an issue'"'"'s trusted triage rows in voc-agents \(7\.50\.00\) > lets the engineering runtime write voc-agents only there and its Kiro listings, create-only \(PutItem\), and nothing else of it$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The listing's grant also allows UpdateItem. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-runtime-grants.ts
+++ b/voc-datalake/lib/stacks/engineering-runtime-grants.ts
@@ -195,1 +195,1 @@
-    sid: 'KiroListingRows', actions: ['dynamodb:PutItem'], resources: [agentsTable.tableArn],
+    sid: 'KiroListingRows', actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem'], resources: [agentsTable.tableArn],
```

## Red

```
 ❯ lib/stacks/hard-cap-guard.test.ts (18 tests | 1 failed | 17 skipped) 29ms
   ❯ an issue's trusted triage rows in voc-agents (7.50.00) (9)
     × lets the engineering runtime write voc-agents only there and its Kiro listings, create-only (PutItem), and nothing else of it 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/hard-cap-guard.test.ts > an issue's trusted triage rows in voc-agents (7.50.00) > lets the engineering runtime write voc-agents only there and its Kiro listings, create-only (PutItem), and nothing else of it
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
+     [
+       "dynamodb:UpdateItem",
+     ],
 ❯ lib/stacks/hard-cap-guard.test.ts:79:80
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/hard-cap-guard.test.ts > an issue's trusted triage rows in voc-agents (7.50.00) > lets the engineering runtime write voc-agents only there and its Kiro listings, create-only (PutItem), and nothing else of it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ lib/stacks/hard-cap-guard.test.ts > an issue's trusted triage rows in voc-agents (7.50.00) > lets the engineering runtime write voc-agents only there and its Kiro listings, create-only (PutItem), and nothing else of it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ lib/stacks/hard-cap-guard.test.ts > an issue's trusted triage rows in voc-agents (7.50.00) > lets the engineering runtime write voc-agents only there and its Kiro listings, create-only (PutItem), and nothing else of it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the listing's grant also allows UpdateItem).
- **real_path**: it drives the product's own code (engineering-runtime-grants.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toStrictEqual` gets the two actions for the listing.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
