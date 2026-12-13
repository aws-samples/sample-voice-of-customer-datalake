---
item: 7.585.00
test: voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack ingestor roles: the migration's rows > lets every ingestor role GetItem the migration's freeze row and the cut-over's mark, their keys only
digest: 6b83f310bfe4b91e792fca08cf017e8be62158cc3d74bbba53034f14c83db4f6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C2 (docs/multi-workspace.md, the cut-over's precondition (e4), question 10): after the close, an S3 object outside ws/ is refused and kept.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/ingestion-stack.test.ts -t '^VocIngestionStack ingestor roles: the migration'"'"'s rows > lets every ingestor role GetItem the migration'"'"'s freeze row and the cut-over'"'"'s mark, their keys only$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Puts back the newRole hunk: ingestor roles no longer get the freeze and mark GetItem grants. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/ingestion-roles.ts
+++ b/voc-datalake/lib/stacks/ingestion-roles.ts
@@ -1,1 +1,1 @@
-    grantMigrationFreezeRead(role, workspacesTable);
-    grantMigrationMarkRead(role, workspacesTable);
+    // (freeze and mark reads dropped from newRole) // voc-eval2 break
```

## Red

```
   → expected [] to strictly equal [ …(3) ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/ingestion-stack.test.ts > VocIngestionStack ingestor roles: the migration's rows > lets every ingestor role GetItem the migration's freeze row and the cut-over's mark, their keys only
AssertionError: expected [] to strictly equal [ …(3) ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack ingestor roles: the migration's rows > lets every ingestor role GetItem the migration's freeze row and the cut-over's mark, their keys only 4ms
Test Files  1 passed (1)
Tests  1 passed | 31 skipped (32)
```

```
✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack ingestor roles: the migration's rows > lets every ingestor role GetItem the migration's freeze row and the cut-over's mark, their keys only 4ms
Test Files  1 passed (1)
Tests  1 passed | 31 skipped (32)
```

```
✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack ingestor roles: the migration's rows > lets every ingestor role GetItem the migration's freeze row and the cut-over's mark, their keys only 4ms
Test Files  1 passed (1)
Tests  1 passed | 31 skipped (32)
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (puts back the newRole hunk: ingestor roles no longer get the freeze and mark GetItem grants.).
- **real_path**: it drives the product's own code (ingestion-roles.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The `expect(reads.filter(...).map(...)).toStrictEqual(roles)` fails because no role holds the freeze or mark condition ([] vs the 3 roles).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
