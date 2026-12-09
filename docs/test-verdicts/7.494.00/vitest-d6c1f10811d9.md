---
item: 7.494.00
test: voc-datalake/lib/stacks/raw-copies.test.ts::raw copies: the API writers > the engagement API may put a workspace's board copies under ws/{one id}/raw/feature_requests/ only (7.494.00)
digest: 0e94ee30e576a85eea947707206bd5f27ad3930290dd83ac55bfb405f1da6752
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 418943abe
tree: f3ee30ba10b1e049c94ba42b1178cd2fe9b64d9b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B2b-3 (voc-mp-g's design, voc-lead.md 21:15; on B2b-2, 7.493.00): a workspace's board requests and +1s keep their raw copies in that workspace.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/raw-copies.test.ts -t '^raw copies: the API writers > the engagement API may put a workspace'"'"'s board copies under ws\/\{one id\}\/raw\/feature_requests\/ only \(7\.494\.00\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to train 33's frozen tip (the `tree` above), with its staged landing fix (tree 1dfa6384) overlaid, recorded at 418943abe.

## Break

The engagement API's grant for a workspace's board copies is widened past ws/{one id}/raw/feature_requests/.

```diff
diff --git a/voc-datalake/lib/stacks/core-buckets.ts b/voc-datalake/lib/stacks/core-buckets.ts
--- a/voc-datalake/lib/stacks/core-buckets.ts
+++ b/voc-datalake/lib/stacks/core-buckets.ts
@@ -74,7 +74,7 @@
 export const WORKSPACE_RAW_LAYER_PREFIX = `${WORKSPACE_DATA_PREFIX}${WORKSPACE_ID_PATTERN}/${RAW_LAYER_PREFIX}`;
 /** A workspace's feedback-board raw copies (7.494.00, lambda/shared/feature_requests_raw.py): the engagement API's
  *  write-once Puts, as `raw/feature_requests/*` for the deployment's. */
-export const WORKSPACE_RAW_FEATURE_REQUESTS_OBJECTS = `${WORKSPACE_RAW_LAYER_PREFIX}feature_requests/*`;
+export const WORKSPACE_RAW_FEATURE_REQUESTS_OBJECTS = `${WORKSPACE_DATA_PREFIX}*/${RAW_LAYER_PREFIX}feature_requests/*`; // voc-eval break
 /**
  * A tenant workspace's page imports, `ws/{ws}/memory-imports/` (the memory API puts the original page, the extractor
  * reads it: lambda/shared/memory_store.py `import_object_key`): as `memory-imports/`.
```

## Red

```
     × the engagement API may put a workspace's board copies under ws/{one id}/raw/feature_requests/ only (7.494.00) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/raw-copies.test.ts > raw copies: the API writers > the engagement API may put a workspace's board copies under ws/{one id}/raw/feature_requests/ only (7.494.00)
AssertionError: expected [] to include 's3:PutObject'
 ❯ expectPutOnly lib/stacks/raw-copies.test.ts:29:19
 ❯ lib/stacks/raw-copies.test.ts:59:5
```

The failure is the test's own expectation, shown above.

## Green

After `core-buckets.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/raw-copies.test.ts > raw copies: the API writers > the engagement API may put a workspace's board copies under ws/{one id}/raw/feature_requests/ only (7.494.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/stacks/raw-copies.test.ts > raw copies: the API writers > the engagement API may put a workspace's board copies under ws/{one id}/raw/feature_requests/ only (7.494.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/stacks/raw-copies.test.ts > raw copies: the API writers > the engagement API may put a workspace's board copies under ws/{one id}/raw/feature_requests/ only (7.494.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **Tests the item.** The engagement API may put a workspace's board copies under ws/{one id}/raw/feature_requests/ only (7.494.00).
- **Real path.** The real stacks synthesized (lib/stacks/core-buckets.ts and the API's grants) and their IAM statements read from the template; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the engagement API's grant for a workspace's board copies is widened past ws/{one id}/raw/feature_requests/), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
