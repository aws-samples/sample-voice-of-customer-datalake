---
item: 7.460.00
test: voc-datalake/lib/stacks/processing-stack-retention-mark.test.ts::the retention worker past the mark > reads the mark's one key for where the deployment moved only, and the freeze row's keys, in its migration policy
digest: c3535292e5c1d71f1d398566e62cbf5f48a0938752d209307328a4e733dfe513
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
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

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) The retention worker's migration policy no longer reads M3's mark. In the scratch tree:

```diff
diff --git a/voc-datalake/lib/stacks/retention-worker.ts b/voc-datalake/lib/stacks/retention-worker.ts
index 4f265c52c..4a8e92955 100644
--- a/voc-datalake/lib/stacks/retention-worker.ts
+++ b/voc-datalake/lib/stacks/retention-worker.ts
@@ -754,7 +754,6 @@ export function createRetentionWorker(scope: Construct, id: string, props: Reten
       workspaceAttributeReadStatement(workspacesTable, DEFAULT_GUARD_ATTRIBUTES, [DEFAULT_GUARD_PARTITION]),
       // 7.460.00: and past the mark, once M3's mark names that workspace (one key, three attributes), only while the
       // freeze row stands (its keys only): from the mark to the opening of writes.
-      workspaceAttributeReadStatement(workspacesTable, MIGRATION_MARK_READ_ATTRIBUTES, [MIGRATION_MARK_PARTITION]),
       migrationFreezeReadStatement(workspacesTable),
       workspaceStatusReadStatement(workspacesTable),
       // 7.506.00: and a workspace's own erasure's Query of its board listing, keys alone (retention-board-grants.ts).
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/processing-stack-retention-mark.test.ts > the retention worker past the mark > reads the mark's one key for where the deployment moved only, and the freeze row's keys, in its migration policy 8ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
 FAIL  lib/stacks/processing-stack-retention-mark.test.ts > the retention worker past the mark > reads the mark's one key for where the deployment moved only, and the freeze row's keys, in its migration policy
AssertionError: expected [ [ 'dynamodb:GetItem', { …(4) } ] ] to strictly equal [ …(2) ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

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
