---
item: 7.581.00
test: voc-datalake/lib/stacks/radar-workspace-iam.test.ts::the Radar scan in a workspace > queries only the platform's listing partition of voc-workspaces, and reads a workspace's status
digest: 4153d38821395f926063c76cb1be9f8300b226a8954af68187ad05d0a19f3d61
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C1 (7.581.00, voc-mp-d's working 7.598.00; docs/multi-workspace.md (e4), "The scheduled jobs"): after the cut-over's mark, every scheduled job leaves the deployment's branch, not only while frozen (the ingestion ticks, Radar, the memory scanner and retention, the brief dispatch, the heartbeat, the adoption rollup), through `shared/migration_mark.deployment_branch_closed` (the freeze, then the mark, uncached; any mark row is moved; a failed read raises); each role reads the mark; the cost rollup reads the freeze alone and keeps writing `DEPLOYMENT#COST`; the heartbeat's default pass runs only in the workspace the mark names.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/radar-workspace-iam.test.ts -t '^the Radar scan in a workspace > queries only the platform'"'"'s listing partition of voc-workspaces, and reads a workspace'"'"'s status$'
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The Radar scan role loses its mark GetItem beside the status and freeze reads. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/radar-scan-worker.ts
+++ b/voc-datalake/lib/stacks/radar-scan-worker.ts
@@ -120,1 +120,1 @@
-  grantMigrationMarkRead(role, props.workspacesTable);
+  // grantMigrationMarkRead(role, props.workspacesTable); // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/radar-workspace-iam.test.ts (5 tests | 1 failed | 4 skipped) 1604ms
   ❯ the Radar scan in a workspace (3)
     × queries only the platform's listing partition of voc-workspaces, and reads a workspace's status 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/radar-workspace-iam.test.ts > the Radar scan in a workspace > queries only the platform's listing partition of voc-workspaces, and reads a workspace's status
AssertionError: expected [ …(2) ] to strictly equal [ …(3) ]
- Expected
+ Received
-   [
-     [
-       "dynamodb:GetItem",
-     ],
-     {
-       "attributes": [
-         "pk",
-         "sk",
-         "migrated_to",
-       ],
-       "keys": [
-         "MIGRATION#mark",
-       ],
-     },
-   ],
 ❯ lib/stacks/radar-workspace-iam.test.ts:68:74
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/radar-workspace-iam.test.ts > the Radar scan in a workspace > queries only the platform's listing partition of voc-workspaces, and reads a workspace's status 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ lib/stacks/radar-workspace-iam.test.ts > the Radar scan in a workspace > queries only the platform's listing partition of voc-workspaces, and reads a workspace's status 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ lib/stacks/radar-workspace-iam.test.ts > the Radar scan in a workspace > queries only the platform's listing partition of voc-workspaces, and reads a workspace's status 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (radar-scan-worker.ts) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (C1's own change put back) it fails at its own assertion: expect(reads.map(...)).toStrictEqual([status, freeze, mark]) fails because the MIGRATION#mark GetItem entry is missing (the Query expect before it still passes).
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
