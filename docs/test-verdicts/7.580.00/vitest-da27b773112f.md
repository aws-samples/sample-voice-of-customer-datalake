---
item: 7.580.00
test: voc-datalake/lib/stacks/retention-migration-default.test.ts::voc-retention with -c migrationDefault > adds nothing without the engineering agents (no engineering erasure to point)
digest: cf9ac44ceab48dd44d79a4740aa663990c08baaa5f40698b6b46c75f58e1b9cf
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 8df117e84
tree: 54ab55a5497343599c21fa03e3a821c7a916a453
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 2b: an erasure by email reaches the engineering copies M2 makes before M3's step 7, and M1 stops declaring `family_forms` (docs/multi-workspace.md, 3g3-c; TENETS.md D5). Outside a migration nothing changes. While a default migrates, the new `-c migrationDefault` (an operator's flag for the migration's window) gives the erasure its reach; without it an erasure that would reach the engineering data fails closed, and M2's two engineering steps (an operator's script) refuse.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/retention-migration-default.test.ts -t '^voc-retention with -c migrationDefault > adds nothing without the engineering agents \(no engineering erasure to point\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to 8df117e84 (the `tree` above), nothing overlaid, recorded at 8df117e84.

## Break

migrationDefaultEnvironment ignores the engineering switch: the variable is set without the engineering agents.

```diff
diff --git a/voc-datalake/lib/utils/migration-default.ts b/voc-datalake/lib/utils/migration-default.ts
--- a/voc-datalake/lib/utils/migration-default.ts
+++ b/voc-datalake/lib/utils/migration-default.ts
@@ -52,5 +52,5 @@
  *  agents (`engineering`), else nothing; the flag is checked on every synth either way (a bad value fails it). */
 export function migrationDefaultEnvironment(scope: IConstruct, engineering: boolean): Record<string, string> {
   const migration = migrationDefaultOf(scope);
-  return migration === undefined || !engineering ? {} : { [MIGRATION_DEFAULT_ENV]: migration };
+  return migration === undefined ? {} : { [MIGRATION_DEFAULT_ENV]: migration }; // voc-eval break
 }
```

## Red

```
     × adds nothing without the engineering agents (no engineering erasure to point) 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/retention-migration-default.test.ts > voc-retention with -c migrationDefault > adds nothing without the engineering agents (no engineering erasure to point)
AssertionError: expected { FEEDBACK_TABLE: { …(1) }, …(15) } to not have property "MIGRATION_DEFAULT_WORKSPACE"
- Expected:
+ Received:
 ❯ lib/stacks/retention-migration-default.test.ts:62:66
```

The failure is the test's own expectation, shown above.

## Green

After `migration-default.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/retention-migration-default.test.ts > voc-retention with -c migrationDefault > adds nothing without the engineering agents (no engineering erasure to point) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ lib/stacks/retention-migration-default.test.ts > voc-retention with -c migrationDefault > adds nothing without the engineering agents (no engineering erasure to point) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ lib/stacks/retention-migration-default.test.ts > voc-retention with -c migrationDefault > adds nothing without the engineering agents (no engineering erasure to point) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Adds nothing without the engineering agents (no engineering erasure to point).
- **Real path.** A deployment without the engineering agents would carry an engineering-erasure variable it has nothing to point at.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (migrationDefaultEnvironment ignores the engineering switch: the variable is set without the engineering agents), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
