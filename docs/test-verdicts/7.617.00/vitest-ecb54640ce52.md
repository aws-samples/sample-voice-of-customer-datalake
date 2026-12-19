---
item: 7.617.00
test: voc-datalake/lib/stacks/hard-cap-guard.test.ts::a Kiro key's models listings in voc-agents (7.617.00) > leaves the engineering runtime, their one writer, without the Deny
digest: 5cbd6dacc9b44462884475c0523d8be4009a345562d8d78c697293c149725294
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/hard-cap-guard.test.ts -t '^a Kiro key'"'"'s models listings in voc-agents \(7\.617\.00\) > leaves the engineering runtime, their one writer, without the Deny$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 18:49 Kiro pins applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The engineering runtime, the listings' one writer, is given the KIRO_LISTING# Deny too. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-runtime-grants.ts
+++ b/voc-datalake/lib/stacks/engineering-runtime-grants.ts
@@ -241,1 +241,2 @@
-export function grantKiroListing(role: iam.IRole, agentsTable: dynamodb.ITable): void {
+export function grantKiroListing(role: iam.IRole, agentsTable: dynamodb.ITable): void {
+  role.addToPrincipalPolicy(kiroListingDenyStatement(agentsTable));
```

## Red

```
 ❯ lib/stacks/hard-cap-guard.test.ts (27 tests | 1 failed | 26 skipped) 29ms
   ❯ a Kiro key's models listings in voc-agents (7.617.00) (9)
     × leaves the engineering runtime, their one writer, without the Deny 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 26 skipped (27)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/hard-cap-guard.test.ts > a Kiro key's models listings in voc-agents (7.617.00) > leaves the engineering runtime, their one writer, without the Deny
AssertionError: expected true to be false // Object.is equality
- Expected
+ Received
- false
+ true
 ❯ lib/stacks/hard-cap-guard.test.ts:169:50
    169|     expect(deniesKiroListings(role, statements)).toBe(false);
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/hard-cap-guard.test.ts > a Kiro key's models listings in voc-agents (7.617.00) > leaves the engineering runtime, their one writer, without the Deny 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

```
 ✓ lib/stacks/hard-cap-guard.test.ts > a Kiro key's models listings in voc-agents (7.617.00) > leaves the engineering runtime, their one writer, without the Deny 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

```
 ✓ lib/stacks/hard-cap-guard.test.ts > a Kiro key's models listings in voc-agents (7.617.00) > leaves the engineering runtime, their one writer, without the Deny 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 26 skipped (27)
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the engineering runtime, the listings' one writer, is given the KIRO_LISTING# Deny too).
- **real_path**: it drives the product's own code (engineering-runtime-grants.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
