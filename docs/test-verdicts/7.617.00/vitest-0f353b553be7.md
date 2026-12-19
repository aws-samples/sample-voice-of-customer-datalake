---
item: 7.617.00
test: voc-datalake/lib/stacks/agent-heartbeat-engineering.test.ts::the heartbeat's membership reads (W1) > reads any workspace's members, the resolver's projections only, without -c engineeringWorkspace
digest: 37bf538b4f9718e951a03b793330f58d079590b94a90a2525f103852cb2e81ff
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



## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/agent-heartbeat-engineering.test.ts -t '^the heartbeat'"'"'s membership reads \(W1\) > reads any workspace'"'"'s members, the resolver'"'"'s projections only, without -c engineeringWorkspace$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2, W1a, W1b v2 and the W1 fixes applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The heartbeat's membership read is the whole workspaces table (`grantReadData`), not the resolver's projections. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/agent-runtime.ts
+++ b/voc-datalake/lib/stacks/agent-runtime.ts
@@ -336,1 +336,1 @@
-    grantWorkspaceMembershipReads(this.props.workspacesTable, role);
+    this.props.workspacesTable.grantReadData(role);
```

## Red

```
 ❯ lib/stacks/agent-heartbeat-engineering.test.ts (9 tests | 1 failed | 8 skipped) 842ms
   ❯ the heartbeat's membership reads (W1) (2)
     × reads any workspace's members, the resolver's projections only, without -c engineeringWorkspace 840ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/agent-heartbeat-engineering.test.ts > the heartbeat's membership reads (W1) > reads any workspace's members, the resolver's projections only, without -c engineeringWorkspace
AssertionError: expected '{"AgentRuntimeAgentHeartbeatRoleDefau…' to match /"dynamodb:LeadingKeys":\["WS#\*"\]/
- Expected:
+ Received:
 ❯ expectAnyWorkspacesMembers lib/stacks/agent-heartbeat-engineering.test.ts:104:22
 ❯ lib/stacks/agent-heartbeat-engineering.test.ts:110:5
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/agent-heartbeat-engineering.test.ts > the heartbeat's membership reads (W1) > reads any workspace's members, the resolver's projections only, without -c engineeringWorkspace 866ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/stacks/agent-heartbeat-engineering.test.ts > the heartbeat's membership reads (W1) > reads any workspace's members, the resolver's projections only, without -c engineeringWorkspace 776ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/stacks/agent-heartbeat-engineering.test.ts > the heartbeat's membership reads (W1) > reads any workspace's members, the resolver's projections only, without -c engineeringWorkspace 872ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the heartbeat's membership read is the whole workspaces table (`grantReadData`), not the resolver's projections).
- **real_path**: it drives the product's own code (agent-runtime.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
