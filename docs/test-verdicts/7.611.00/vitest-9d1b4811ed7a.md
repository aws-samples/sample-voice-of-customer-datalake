---
item: 7.611.00
test: voc-datalake/lib/stacks/processing-stack-retention-gone-copies.test.ts::the retention worker's erase_gone_copies > names the attributes the mode projects (LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES)
digest: 3bc3292ff14e498bdcecc8b5eb2df6b1d3a204baaa6b62d99eb17e647b926421
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/processing-stack-retention-gone-copies.test.ts -t '^the retention worker'"'"'s erase_gone_copies > names the attributes the mode projects \(LOCKSTEP with gone_copies\.py RECORD_ATTRIBUTES\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The grant's attribute list swaps parts and pages, out of LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES.

```diff
diff --git a/voc-datalake/lib/utils/workspace-resolution-grants.ts b/voc-datalake/lib/utils/workspace-resolution-grants.ts
--- a/voc-datalake/lib/utils/workspace-resolution-grants.ts
+++ b/voc-datalake/lib/utils/workspace-resolution-grants.ts
@@ -273,7 +273,7 @@
 }
 
 /** LOCKSTEP with lambda/jobs/retention/gone_copies.py `RECORD_ATTRIBUTES` (7.611.00). */
-export const GONE_RECORD_ATTRIBUTES = ['pk', 'sk', 'gone', 'parts', 'pages'] as const;
+export const GONE_RECORD_ATTRIBUTES = ['pk', 'sk', 'gone', 'pages', 'parts'] as const;  // voc-eval break
 
 /** voc-retention's `erase_gone_copies` (7.611.00, the owner's item 1 of 12-15): it reads M3's records of the sources
  *  gone since M2 copied them (scripts/workspaces/migrate_copy.py `objects_gone_records`, in default's control
```

## Red

```
     × names the attributes the mode projects (LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES) 4ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/processing-stack-retention-gone-copies.test.ts > the retention worker's erase_gone_copies > names the attributes the mode projects (LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES)
AssertionError: expected [ Array(5) ] to strictly equal [ Array(5) ]
- Expected
+ Received
-   "pages",
+   "pages",
 ❯ lib/stacks/processing-stack-retention-gone-copies.test.ts:46:19
```

## Green

After `workspace-resolution-grants.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/processing-stack-retention-gone-copies.test.ts > the retention worker's erase_gone_copies > names the attributes the mode projects (LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/processing-stack-retention-gone-copies.test.ts > the retention worker's erase_gone_copies > names the attributes the mode projects (LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/processing-stack-retention-gone-copies.test.ts > the retention worker's erase_gone_copies > names the attributes the mode projects (LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Names the attributes the mode projects (LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the grant's attribute list swaps parts and pages, out of LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
