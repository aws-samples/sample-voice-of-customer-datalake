---
item: 7.586.00
test: voc-datalake/lib/stacks/email-intake-workspaces.test.ts::email inbox: a workspace's mail (E2) > reads of voc-workspaces a workspace's status, the migration's freeze row and the cut-over's mark only
digest: a8bf068c5cc66d5358b42f958de03c304014408b71e9026b206fc996d987335f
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

The route split's slice C3 (docs/multi-workspace.md, the cut-over's precondition (e4), question 9): after the close, email to the deployment's aliases is default's.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/email-intake-workspaces.test.ts -t '^email inbox: a workspace'"'"'s mail \(E2\) > reads of voc-workspaces a workspace'"'"'s status, the migration'"'"'s freeze row and the cut-over'"'"'s mark only$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The intake worker loses its GetItem on the migration's freeze row. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/email-intake.ts
+++ b/voc-datalake/lib/stacks/email-intake.ts
@@ -1,1 +1,1 @@
-  grantMigrationFreezeRead(role, props.workspacesTable);
+  // voc-eval2 break: the freeze read grant removed
```

## Red

```
   → expected [ { …(2) }, { …(2) } ] to strictly equal [ { …(2) }, { …(2) }, { …(2) } ]
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/email-intake-workspaces.test.ts > email inbox: a workspace's mail (E2) > reads of voc-workspaces a workspace's status, the migration's freeze row and the cut-over's mark only
AssertionError: expected [ { …(2) }, { …(2) } ] to strictly equal [ { …(2) }, { …(2) }, { …(2) } ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/email-intake-workspaces.test.ts > email inbox: a workspace's mail (E2) > reads of voc-workspaces a workspace's status, the migration's freeze row and the cut-over's mark only 3ms
Test Files  1 passed (1)
Tests  1 passed | 4 skipped (5)
```

```
✓ lib/stacks/email-intake-workspaces.test.ts > email inbox: a workspace's mail (E2) > reads of voc-workspaces a workspace's status, the migration's freeze row and the cut-over's mark only 3ms
Test Files  1 passed (1)
Tests  1 passed | 4 skipped (5)
```

```
✓ lib/stacks/email-intake-workspaces.test.ts > email inbox: a workspace's mail (E2) > reads of voc-workspaces a workspace's status, the migration's freeze row and the cut-over's mark only 2ms
Test Files  1 passed (1)
Tests  1 passed | 4 skipped (5)
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (the intake worker loses its GetItem on the migration's freeze row.).
- **real_path**: it drives the product's own code (email-intake.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The `toStrictEqual([status, freeze, mark])` fails because only the status and mark statements remain.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
