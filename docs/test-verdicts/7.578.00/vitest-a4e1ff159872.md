---
item: 7.578.00
test: voc-datalake/lib/stacks/engineering-broker.test.ts::the engineering broker under M3's freeze (3g3-c Option A's rest, slice 2) > reads the freeze row, the mark and the guard, each its own GetItem, and names the table
digest: ae57ea400e3ef6a5e184df312570fc3ed987f81cf6449ece6ee4fddbf728bf23
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 2a: the engineering agents' writes are refused under M3's freeze, and M1 counts a live engineering run as busy (docs/multi-workspace.md, the cut-over mark's preconditions). Nothing changes before a freeze row or a mark exists, and only M3's script, its `run --apply` still refused, writes one.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-broker.test.ts -t '^the engineering broker under M3'"'"'s freeze \(3g3-c Option A'"'"'s rest, slice 2\) > reads the freeze row, the mark and the guard, each its own GetItem, and names the table$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to 0cee5f603 (the `tree` above), nothing overlaid, recorded at 0cee5f603.

## Break

the broker is not told the voc-workspaces table, so its freeze reader cannot find the freeze row and every code-host write fails closed

```diff
diff --git a/voc-datalake/lib/stacks/engineering-broker.ts b/voc-datalake/lib/stacks/engineering-broker.ts
--- a/voc-datalake/lib/stacks/engineering-broker.ts
+++ b/voc-datalake/lib/stacks/engineering-broker.ts
@@ -231,7 +231,7 @@
         ENGINEERING_WORKSPACE_BUCKET: props.workspaceBucket.bucketName,
         AGGREGATES_TABLE: props.aggregatesTable.tableName,
         ENGINEERING_CONNECTIONS_TABLE: props.agentsTable.tableName,
-        WORKSPACES_TABLE: props.workspacesTable.tableName,
+        // WORKSPACES_TABLE: props.workspacesTable.tableName, // voc-eval break
       },
       serviceName: 'voc-engineering-broker',
     });
```

## Red

```
     × reads the freeze row, the mark and the guard, each its own GetItem, and names the table 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 25 skipped (26)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-broker.test.ts > the engineering broker under M3's freeze (3g3-c Option A's rest, slice 2) > reads the freeze row, the mark and the guard, each its own GetItem, and names the table
AssertionError: expected { …(14) } to have property "WORKSPACES_TABLE"
 ❯ lib/stacks/engineering-broker.test.ts:310:8
```

The failure is the test's own expectation, shown above.

## Green

After `engineering-broker.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/engineering-broker.test.ts > the engineering broker under M3's freeze (3g3-c Option A's rest, slice 2) > reads the freeze row, the mark and the guard, each its own GetItem, and names the table 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 25 skipped (26)
```

```
 ✓ lib/stacks/engineering-broker.test.ts > the engineering broker under M3's freeze (3g3-c Option A's rest, slice 2) > reads the freeze row, the mark and the guard, each its own GetItem, and names the table 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 25 skipped (26)
```

```
 ✓ lib/stacks/engineering-broker.test.ts > the engineering broker under M3's freeze (3g3-c Option A's rest, slice 2) > reads the freeze row, the mark and the guard, each its own GetItem, and names the table 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 25 skipped (26)
```

## Reasons

- **Tests the item.** Reads the freeze row, the mark and the guard, each its own GetItem, and names the table.
- **Real path.** synthesizes the real processing stack with the engineering agents on and reads the broker function's grants and environment; FREEZE_REFUSAL_READS is the pinned stand-in for the three grants
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the broker is not told the voc-workspaces table, so its freeze reader cannot find the freeze row and every code-host write fails closed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
