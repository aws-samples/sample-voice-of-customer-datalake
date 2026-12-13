---
item: 7.580.00
test: voc-datalake/lib/utils/migration-default.test.ts::-c migrationDefault > refuses -c engineeringWorkspace beside it: the step 7 deploy's flag takes its place
digest: 0523ee1a0cb899618b56e8ec4dd1ad33504c55c59756be7cd9078625d89349a6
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/migration-default.test.ts -t '^-c migrationDefault > refuses -c engineeringWorkspace beside it: the step 7 deploy'"'"'s flag takes its place$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to 8df117e84 (the `tree` above), nothing overlaid, recorded at 8df117e84.

## Break

The flag is accepted beside -c engineeringWorkspace when both name the same id.

```diff
diff --git a/voc-datalake/lib/utils/migration-default.ts b/voc-datalake/lib/utils/migration-default.ts
--- a/voc-datalake/lib/utils/migration-default.ts
+++ b/voc-datalake/lib/utils/migration-default.ts
@@ -32,7 +32,7 @@
 export function migrationDefaultOf(scope: IConstruct): string | undefined {
   const raw = workspaceIdContextOf(scope, MIGRATION_DEFAULT_CONTEXT_KEY);
   if (raw === undefined) return undefined;
-  if (engineeringWorkspaceOf(scope) !== undefined) {
+  if (engineeringWorkspaceOf(scope) !== undefined && engineeringWorkspaceOf(scope) !== raw) { // voc-eval break
     throw new Error(`-c ${MIGRATION_DEFAULT_CONTEXT_KEY} is for the time before the cut-over's step 7, and ` +
       `-c ${ENGINEERING_WORKSPACE_CONTEXT_KEY} takes its place at that deploy: drop -c ${MIGRATION_DEFAULT_CONTEXT_KEY}.`);
   }
```

## Red

```
     × refuses -c engineeringWorkspace beside it: the step 7 deploy's flag takes its place 30ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/utils/migration-default.test.ts > -c migrationDefault > refuses -c engineeringWorkspace beside it: the step 7 deploy's flag takes its place
AssertionError: expected [Function] to throw an error
- Expected:
+ Received:
 ❯ lib/utils/migration-default.test.ts:39:8
```

The failure is the test's own expectation, shown above.

## Green

After `migration-default.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/utils/migration-default.test.ts > -c migrationDefault > refuses -c engineeringWorkspace beside it: the step 7 deploy's flag takes its place 28ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ lib/utils/migration-default.test.ts > -c migrationDefault > refuses -c engineeringWorkspace beside it: the step 7 deploy's flag takes its place 29ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ lib/utils/migration-default.test.ts > -c migrationDefault > refuses -c engineeringWorkspace beside it: the step 7 deploy's flag takes its place 29ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** Refuses -c engineeringWorkspace beside it: the step 7 deploy's flag takes its place.
- **Real path.** The step 7 deploy could keep -c migrationDefault beside -c engineeringWorkspace instead of dropping it.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the flag is accepted beside -c engineeringWorkspace when both name the same id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
