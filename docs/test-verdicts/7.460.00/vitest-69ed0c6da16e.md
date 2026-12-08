---
item: 7.460.00
test: voc-datalake/lib/stacks/processing-stack-retention-mark.test.ts::the retention worker past the mark > reads the mark's one key for where the deployment moved only, and the freeze row's keys, in its migration policy
digest: 94a356c18f6b931d1e073516fc4aab34cb9bde55d76925466d1bcb863f8d1154
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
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

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged), with vitest; `--reporter=verbose` was added to show the passing line.

## Break

The retention worker's migration policy no longer reads M3's mark. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/retention-worker.ts
+++ b/voc-datalake/lib/stacks/retention-worker.ts
@@ -1,1 +1,1 @@
-      workspaceAttributeReadStatement(workspacesTable, MIGRATION_MARK_READ_ATTRIBUTES, [MIGRATION_MARK_PARTITION]),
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
