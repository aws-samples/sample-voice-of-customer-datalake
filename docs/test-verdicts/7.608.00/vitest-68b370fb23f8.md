---
item: 7.608.00
test: voc-datalake/lib/stacks/engineering-bus.test.ts::the engineering bus > cannot take a deployed 7.607.00 bus to this shape in one deploy: 7.608.00's Upgrade notes' two deploys
digest: 09c2ce893d0fc7b3cda67a61ac9ee8d230ca0755fed6db969c5cb3397b7d65ba
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 76ca25ebf
tree: 5ad220717216015f53c0fec8b9a1dbf905f49350
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-bus.test.ts -t '^the engineering bus > cannot take a deployed 7\.607\.00 bus to this shape in one deploy: 7\.608\.00'"'"'s Upgrade notes'"'"' two deploys$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of 7.608.00's landing fixes, 76ca25ebf (tree 5ad22071), the gate's own pinned command. The author's tree was not edited.

## Break

The drain switch is inverted: without -c engineeringBusDrain=true no agent role is a publisher (the agents never come back), so the flag-on template is the drained shape and one deploy over 7.607.00 only shrinks the policy: its peak stays under 10,240. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-runtime.ts
+++ b/voc-datalake/lib/stacks/engineering-runtime.ts
@@ -501,1 +501,1 @@
-    if (!flag(this, ENGINEERING_BUS_DRAIN_CONTEXT_KEY)) peers.addPublisher(busStatementId(agentRole, id), role, busSource(agentRole));
+    if (flag(this, ENGINEERING_BUS_DRAIN_CONTEXT_KEY)) peers.addPublisher(busStatementId(agentRole, id), role, busSource(agentRole));  // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/engineering-bus.test.ts (39 tests | 1 failed | 38 skipped) 4222ms
   ❯ the engineering bus (39)
     × cannot take a deployed 7.607.00 bus to this shape in one deploy: 7.608.00's Upgrade notes' two deploys 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 38 skipped (39)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/engineering-bus.test.ts > the engineering bus > cannot take a deployed 7.607.00 bus to this shape in one deploy: 7.608.00's Upgrade notes' two deploys
AssertionError: expected [ true, false, true ] to strictly equal [ true, true, true ]
- Expected
+ Received
-   true,
+   false,
 ❯ lib/stacks/engineering-bus.test.ts:269:75
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > cannot take a deployed 7.607.00 bus to this shape in one deploy: 7.608.00's Upgrade notes' two deploys 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 38 skipped (39)
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > cannot take a deployed 7.607.00 bus to this shape in one deploy: 7.608.00's Upgrade notes' two deploys 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 38 skipped (39)
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > cannot take a deployed 7.607.00 bus to this shape in one deploy: 7.608.00's Upgrade notes' two deploys 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 38 skipped (39)
```

## Reasons

- **tests_item**: the test pins one of 7.608.00's bus-policy landing fix's rules, the one the break above breaks (the drain switch is inverted: without -c engineeringBusDrain=true no agent role is a publisher (the agents never come back), so the flag-on template is the drained shape and one deploy over 7.607.00 only shrinks the policy: its peak stays under 10,240).
- **real_path**: it drives the product's own code (engineering-runtime.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([policyLength(deployed.values()) < 10_240, peakOver(deployed, policies) > 10_240, policyLength(...) < 10_240]).toStrictEqual([true, true, true]) gets [true, false, true]
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
