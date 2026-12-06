---
item: 7.375.00
test: voc-datalake/lib/stacks/memory-agents-stack.test.ts::memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3)
digest: 23325f7cb6bbba7462ab2450b351f85be51a181624c080829e1d089cd9f42e45
verdict: ACCEPT
evaluator: voc-eval/240
author: voc-mp-d/author
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/memory-agents-stack.test.ts -t '^memory workers \(VocProcessingStack\) > scanner: reads the migration'"'"'s freeze row, its keys only \(3h-M3s-3\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to train 11's frozen tip (the `tree` above), recorded at 1454d1a9e.

## Break

The memory scanner's role gets no read of the freeze row.

```diff
diff --git a/voc-datalake/lib/stacks/memory-workers.ts b/voc-datalake/lib/stacks/memory-workers.ts
--- a/voc-datalake/lib/stacks/memory-workers.ts
+++ b/voc-datalake/lib/stacks/memory-workers.ts
@@ -166,7 +166,6 @@
     const workspaceEnv = grantWorkspaceMembershipReads(workspacesTable, role);
     // The deployment's sessions are left while the migration's freeze is set (scanner `_unless_frozen`): that one
     // row, its keys only.
-    grantMigrationFreezeRead(role, workspacesTable);
     kmsKey.grantEncryptDecrypt(role);
     this.extractQueue.grantSendMessages(role);
 
```

## Red

```
     × scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 55 skipped (56)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3)
AssertionError: expected [] to strictly equal [ Array(1) ]
- Expected
+ Received
- [
-   {
-     "Action": "dynamodb:GetItem",
-     "Condition": {
-       "ForAllValues:StringEquals": {
-         "dynamodb:Attributes": [
-           "pk",
-           "sk",
-         ],
-       },
-       "ForAllValues:StringLike": {
-         "dynamodb:LeadingKeys": [
-           "MIGRATION#freeze",
-         ],
-       },
-       "Null": {
-         "dynamodb:Attributes": "false",
-       },
-       "StringEqualsIfExists": {
-         "dynamodb:Select": "SPECIFIC_ATTRIBUTES",
-       },
-     },
-   },
- ]
+ []
 ❯ expectFreezeReadOnly lib/stacks/memory-agents-stack.test.ts:243:25
 ❯ lib/stacks/memory-agents-stack.test.ts:248:5
```

The failure is the test's own expectation, shown above.

## Green

After `memory-workers.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 55 skipped (56)
```

```
 ✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 55 skipped (56)
```

```
 ✓ lib/stacks/memory-agents-stack.test.ts > memory workers (VocProcessingStack) > scanner: reads the migration's freeze row, its keys only (3h-M3s-3) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 55 skipped (56)
```

## Reasons

- **Tests the item.** Scanner: reads the migration's freeze row, its keys only (3h-M3s-3).
- **Real path.** The real CDK stacks synthesised (`lib/stacks/`), the template's IAM statements and rule ids read as deployed; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the memory scanner's role gets no read of the freeze row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
