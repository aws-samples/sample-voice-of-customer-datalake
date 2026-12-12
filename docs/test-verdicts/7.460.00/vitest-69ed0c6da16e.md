---
item: 7.460.00
test: voc-datalake/lib/stacks/processing-stack-retention-mark.test.ts::the retention worker past the mark > reads the mark's one key for where the deployment moved only, and the freeze row's keys, in its migration policy
digest: a28593ee5a11b51c7ccfead70dd942808b1c5f3e29558d5d9cd767061e211d45
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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

3h-M3's cut-over, slice M3-4 part 1: from the mark to the opening of writes, a deployment-scope erasure still reaches
default's copies (`migrating_default` reads M3's mark and the freeze row). The retention worker's migration policy
lets it read the mark's one key (`pk`, `sk`, `migrated_to`) and the freeze row's keys, nothing else.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/processing-stack-retention-mark.test.ts -t '^the retention worker past the mark > reads the mark'"'"'s one key for where the deployment moved only, and the freeze row'"'"'s keys, in its migration policy$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

(Refitted to the code as it is now, the same rule: the retention worker's migration policy no longer reads M3's mark.) The retention worker's migration policy no longer reads M3's mark. In the scratch tree:

```diff
diff --git a/voc-datalake/lib/stacks/retention-worker.ts b/voc-datalake/lib/stacks/retention-worker.ts
index b41971485..039a65ca2 100644
--- a/voc-datalake/lib/stacks/retention-worker.ts
+++ b/voc-datalake/lib/stacks/retention-worker.ts
@@ -757,7 +757,6 @@ export function createRetentionWorker(scope: Construct, id: string, props: Reten
       workspaceAttributeReadStatement(workspacesTable, DEFAULT_GUARD_ATTRIBUTES, [DEFAULT_GUARD_PARTITION]),
       // 7.460.00: and past the mark, once M3's mark names that workspace (one key, three attributes), only while the
       // freeze row stands (its keys, and M3's hold below): from the mark to the opening of writes.
-      workspaceAttributeReadStatement(workspacesTable, MIGRATION_MARK_READ_ATTRIBUTES, [MIGRATION_MARK_PARTITION]),
       // 7.533.00: and M3's hold on that row (its holder, held_at, hold_until): a run of the deployment's scope
       // waits while it stands (lambda/jobs/retention/migration_hold.py, TENETS.md D5).
       migrationHoldReadStatement(workspacesTable),
```

## Red

```
   → expected [ [ 'dynamodb:GetItem', { …(4) } ] ] to strictly equal [ …(2) ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/processing-stack-retention-mark.test.ts > the retention worker past the mark > reads the mark's one key for where the deployment moved only, and the freeze row's keys, in its migration policy
AssertionError: expected [ [ 'dynamodb:GetItem', { …(4) } ] ] to strictly equal [ …(2) ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/processing-stack-retention-mark.test.ts > the retention worker past the mark > reads the mark's one key for where the deployment moved only, and the freeze row's keys, in its migration policy 5ms
Test Files  1 passed (1)
Tests  1 passed (1)
```

```
✓ lib/stacks/processing-stack-retention-mark.test.ts > the retention worker past the mark > reads the mark's one key for where the deployment moved only, and the freeze row's keys, in its migration policy 5ms
Test Files  1 passed (1)
Tests  1 passed (1)
```

```
✓ lib/stacks/processing-stack-retention-mark.test.ts > the retention worker past the mark > reads the mark's one key for where the deployment moved only, and the freeze row's keys, in its migration policy 5ms
Test Files  1 passed (1)
Tests  1 passed (1)
```

## Reasons

- **tests_item**: the retention worker's migration policy reads the mark's one key for `migrated_to` only, and the
  freeze row's keys.
- **real_path**: the CDK app's own synth of the processing stack (`lib/stacks/retention-worker.ts`), the policy read
  from the template.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected key and attributes are the test's literals (LOCKSTEP with migration_mark.py), not
  values the stack computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep (a synth in process).
- **runs_in_gate**: an `it` of a `describe` in the CDK suite's vitest files, with no skip.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test unchanged, its Break refitted (the same changed lines); taken for voc-eval2 (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test unchanged, its Break refitted (the same changed lines; their context moved). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4): not carried by m3-2-freeze, and its Break's context had moved; the test unchanged, its Break refitted by hand to the same changed line. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.460.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
