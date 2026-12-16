---
item: 7.608.00
test: voc-datalake/lib/stacks/engineering-bus.test.ts::the engineering bus > takes a deployed 7.607.00 bus to this shape in two deploys under the quota: drained first, then the agents back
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-bus.test.ts -t '^the engineering bus > takes a deployed 7\.607\.00 bus to this shape in two deploys under the quota: drained first, then the agents back$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of 7.608.00's landing fixes, 76ca25ebf (tree 5ad22071), the gate's own pinned command. The author's tree was not edited.

## Break

The shared agent statement is split back into one statement per role (each role's own literal source and its own sid, as in 7.607.00), so the flag-on bus policy goes back to ~10.7k characters and step 2 (the agents back over the drained policy) peaks over 10,240. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/engineering-runtime.ts
+++ b/voc-datalake/lib/stacks/engineering-runtime.ts
@@ -151,6 +151,6 @@
-  return eventSource(`\${aws:PrincipalTag/${AGENT_ROLE_TAG}}`);
-}
-
-/** The bus policy's statement id of `agentRole`'s pin: the shared one, or the coordinator's and the coach's own. */
-function busStatementId(agentRole: string, id: string): string {
-  return agentRole === 'coordinator' || agentRole === 'coach' ? id : 'Agents';
+  return eventSource(agentRole);  // voc-eval2 break
+}
+
+/** The bus policy's statement id of `agentRole`'s pin: the shared one, or the coordinator's and the coach's own. */
+function busStatementId(agentRole: string, id: string): string {
+  return agentRole === 'coordinator' || agentRole === 'coach' ? id : id;  // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/engineering-bus.test.ts (39 tests | 1 failed | 38 skipped) 4368ms
   ❯ the engineering bus (39)
     × takes a deployed 7.607.00 bus to this shape in two deploys under the quota: drained first, then the agents back 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 38 skipped (39)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/engineering-bus.test.ts > the engineering bus > takes a deployed 7.607.00 bus to this shape in two deploys under the quota: drained first, then the agents back
AssertionError: expected [ true, false ] to strictly equal [ true, true ]
- Expected
+ Received
-   true,
+   false,
 ❯ lib/stacks/engineering-bus.test.ts:246:46
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > takes a deployed 7.607.00 bus to this shape in two deploys under the quota: drained first, then the agents back 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 38 skipped (39)
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > takes a deployed 7.607.00 bus to this shape in two deploys under the quota: drained first, then the agents back 17ms
 Test Files  1 passed (1)
      Tests  1 passed | 38 skipped (39)
```

```
 ✓ lib/stacks/engineering-bus.test.ts > the engineering bus > takes a deployed 7.607.00 bus to this shape in two deploys under the quota: drained first, then the agents back 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 38 skipped (39)
```

## Reasons

- **tests_item**: the test pins one of 7.608.00's bus-policy landing fix's rules, the one the break above breaks (the shared agent statement is split back into one statement per role (each role's own literal source and its own sid, as in 7.607.00), so the flag-on bus policy goes back to ~10.7k characters and step 2 (the agents back over the drained policy) peaks over 10,240).
- **real_path**: it drives the product's own code (engineering-runtime.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect([step1 < 10_240, step2 < 10_240]).toStrictEqual([true, true]) gets [true, false]
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
