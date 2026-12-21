---
item: 7.615.00
test: voc-datalake/lib/stacks/engineering-runtime-kiro.test.ts::a Kiro key's models listing, on the runtime's role > writes a Kiro models listing's one row create-only: PutItem on KIRO_LISTING#* alone (7.615.00, D2b-2)
digest: eb906984af4b85a23096032ba682c8f929c8170aabf9690a2ac0979133392303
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-runtime-kiro.test.ts -t '^a Kiro key'"'"'s models listing, on the runtime'"'"'s role > writes a Kiro models listing'"'"'s one row create-only: PutItem on KIRO_LISTING#\* alone \(7\.615\.00, D2b-2\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The listing's grant holds its partition by `ForAnyValue`, so one key of the partition is enough. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-runtime-grants.ts
+++ b/voc-datalake/lib/stacks/engineering-runtime-grants.ts
@@ -243,2 +243,2 @@
-    sid: 'KiroListingRows', actions: ['dynamodb:PutItem'], resources: [agentsTable.tableArn],
-    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [KIRO_LISTING_PARTITIONS] } },
+    sid: 'KiroListingRows', actions: ['dynamodb:PutItem'], resources: [agentsTable.tableArn],
+    conditions: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [KIRO_LISTING_PARTITIONS] } },
```

## Red

```
 ❯ lib/stacks/engineering-runtime-kiro.test.ts (2 tests | 1 failed | 1 skipped) 2956ms
   ❯ a Kiro key's models listing, on the runtime's role (2)
     × writes a Kiro models listing's one row create-only: PutItem on KIRO_LISTING#* alone (7.615.00, D2b-2) 13ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/engineering-runtime-kiro.test.ts > a Kiro key's models listing, on the runtime's role > writes a Kiro models listing's one row create-only: PutItem on KIRO_LISTING#* alone (7.615.00, D2b-2)
AssertionError: expected { Sid: 'KiroListingRows', …(4) } to match object { Effect: 'Allow', …(2) }
- Expected
+ Received
-     "ForAllValues:StringLike": {
+     "ForAnyValue:StringLike": {
 ❯ lib/stacks/engineering-runtime-kiro.test.ts:37:42
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-runtime-kiro.test.ts > a Kiro key's models listing, on the runtime's role > writes a Kiro models listing's one row create-only: PutItem on KIRO_LISTING#* alone (7.615.00, D2b-2) 16ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ lib/stacks/engineering-runtime-kiro.test.ts > a Kiro key's models listing, on the runtime's role > writes a Kiro models listing's one row create-only: PutItem on KIRO_LISTING#* alone (7.615.00, D2b-2) 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ lib/stacks/engineering-runtime-kiro.test.ts > a Kiro key's models listing, on the runtime's role > writes a Kiro models listing's one row create-only: PutItem on KIRO_LISTING#* alone (7.615.00, D2b-2) 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the listing's grant holds its partition by `ForAnyValue`, so one key of the partition is enough).
- **real_path**: it drives the product's own code (engineering-runtime-grants.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toMatchObject` gets `ForAnyValue:StringLike`.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 956c28fc7da744168f48f4d877bf66b90526081d: the Break above is the earlier one's rule on the code as 7.625.00's S3 left it (the same rule (the listing's PutItem is held to KIRO_LISTING# keys by ForAllValues), on the KiroListingRows statement alone: KiroListingReads (7.616.00) has the same condition line, so the diff names its sid line too); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
