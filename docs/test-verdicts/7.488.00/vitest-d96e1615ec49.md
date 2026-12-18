---
item: 7.488.00
test: voc-datalake/lib/stacks/radar-exa-parameter.test.ts::voc-radar-scan > is told the workspaces' prefix, and decrypts a workspace's key through SSM for that name only
digest: d6e7e84ca343f76bb1848ca1f7aa786b7251c5e12082d9f8d50034fe43733c15
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's own Radar Exa key (the owner's decision of 2026-12-08, option B, with A as the stopgap): each
workspace's admins store and remove its own key, only its scans use it, and the migration copies the deployment's key
into `default`'s. Before this release a workspace kept no key (its key routes answered 409) and its scans never used
Exa.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/radar-exa-parameter.test.ts -t '^voc-radar-scan > is told the workspaces'"'"' prefix, and decrypts a workspace'"'"'s key through SSM for that name only$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) The scan is never told the workspaces' parameter prefix. In the scratch tree:

```diff
diff --git a/voc-datalake/lib/stacks/radar-scan-worker.ts b/voc-datalake/lib/stacks/radar-scan-worker.ts
index d891710d4..910a3b7fe 100644
--- a/voc-datalake/lib/stacks/radar-scan-worker.ts
+++ b/voc-datalake/lib/stacks/radar-scan-worker.ts
@@ -138,7 +138,6 @@
     RADAR_TABLE: radarTable.tableName,
     AGGREGATES_TABLE: aggregatesTable.tableName,
     RADAR_EXA_PARAMETER: radarExaParameterName(props.deploymentPrefix),
-    ...workspaceExaEnv,
     WORKSPACES_TABLE: props.workspacesTable.tableName,
     POWERTOOLS_SERVICE_NAME: RADAR_SCAN_FUNCTION_BASE_NAME,
     LOG_LEVEL: 'INFO',
```

## Red

```
 ❯ lib/stacks/radar-exa-parameter.test.ts (12 tests | 1 failed | 11 skipped) 2384ms
   ❯ voc-radar-scan (3)
     × is told the workspaces' prefix, and decrypts a workspace's key through SSM for that name only 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/radar-exa-parameter.test.ts > voc-radar-scan > is told the workspaces' prefix, and decrypts a workspace's key through SSM for that name only
AssertionError: expected undefined to be '/voc/ws' // Object.is equality
- Expected:
+ Received:
 ❯ lib/stacks/radar-exa-parameter.test.ts:101:72
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-scan > is told the workspaces' prefix, and decrypts a workspace's key through SSM for that name only 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-scan > is told the workspaces' prefix, and decrypts a workspace's key through SSM for that name only 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-scan > is told the workspaces' prefix, and decrypts a workspace's key through SSM for that name only 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **tests_item**: The scan's WORKSPACE_PARAMETER_PREFIX is /voc/ws and it may kms:Decrypt the key through SSM only.
- **real_path**: the item's own code (`lib/stacks/radar-scan-worker.ts`), in the CDK app's own synth, each function's role and environment read from the template.
- **fails_on_break**: with the break above, the test is red at its own `expect` (Red).
- **not_tautology**: the expected values are the test's literals, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep.
- **runs_in_gate**: an `it` of a `describe` in its suite's vitest files, with no skip.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test unchanged, its Break refitted (the same changed lines); taken for voc-eval2 (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.488.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
