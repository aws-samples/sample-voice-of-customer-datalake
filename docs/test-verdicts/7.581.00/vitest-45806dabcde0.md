---
item: 7.581.00
test: voc-datalake/lib/stacks/briefing-worker.test.ts::VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen)
digest: 4e052f0807c37d40b1e355e874fb3a4d246e61137bf6ca1dab17fdcfeadd0169
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/briefing-worker.test.ts -t '^VocProcessingStack: the brief worker > reads voc-workspaces'"'"' migration freeze row only, its keys \(3h-M3s-4: the dispatch skips while frozen\)$'
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 57 (0ed0a38e1, tree 11802946e), the
gate's own pinned command; pre-judged GO at bdcec3cc8 (voc-eval2's 02:17), judged again here.

## Break

The brief dispatch role loses its GetItem on the cut-over's mark row, so it reads the freeze row alone. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/briefing-worker.ts
+++ b/voc-datalake/lib/stacks/briefing-worker.ts
@@ -1,1 +1,1 @@
-  grantMigrationMarkRead(role, props.workspacesTable);
+  // grantMigrationMarkRead(role, props.workspacesTable); // voc-eval2 break
```

## Red

```
   → expected [ { …(2) } ] to strictly equal [ { …(2) }, { …(2) } ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen)
AssertionError: expected [ { …(2) } ] to strictly equal [ { …(2) }, { …(2) } ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen) 11ms
Test Files  1 passed (1)
Tests  1 passed | 9 skipped (10)
```

```
✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen) 9ms
Test Files  1 passed (1)
Tests  1 passed | 9 skipped (10)
```

```
✓ lib/stacks/briefing-worker.test.ts > VocProcessingStack: the brief worker > reads voc-workspaces' migration freeze row only, its keys (3h-M3s-4: the dispatch skips while frozen) 5ms
Test Files  1 passed (1)
Tests  1 passed | 9 skipped (10)
```

## Reasons

- **tests_item**: the test pins one of C1's rules, the one the break above breaks.
- **real_path**: it drives the product's own code (briefing-worker.ts) with only its store, clock or clients faked
  by the test's own fakes (moto where it reads a table); what it asserts is that code's answer.
- **fails_on_break**: with the break above (C1's own change put back) it fails at its own assertion: expect(onWorkspaces.map(...)).toStrictEqual([freeze GetItem, mark GetItem]) fails because only the freeze statement is left on Workspaces.
- **not_tautology**: the expected values are the test's literals or the server's own constants; the break changes only
  the product lines above.
- **stable_3x**: three green runs alone on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
