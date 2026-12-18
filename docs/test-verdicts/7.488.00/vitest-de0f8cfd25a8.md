---
item: 7.488.00
test: voc-datalake/lib/stacks/radar-exa-parameter.test.ts::voc-radar-api > names the workspace key as the code builds it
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/radar-exa-parameter.test.ts -t '^voc-radar-api > names the workspace key as the code builds it$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) CDK names the workspace key's last segment 'radar_exa', unlike the Python code's '_radar_exa'. In the scratch tree:

```diff
diff --git a/voc-datalake/lib/utils/workspace-secrets.ts b/voc-datalake/lib/utils/workspace-secrets.ts
index d0d74cb63..ce686433f 100644
--- a/voc-datalake/lib/utils/workspace-secrets.ts
+++ b/voc-datalake/lib/utils/workspace-secrets.ts
@@ -141,7 +141,7 @@
  * plugins' parameters and drops it (shared/workspace_credentials.py `read_workspace`: not a plugin id), and every
  * other read or write builds its name from a validated plugin id, so no route returns or changes it.
  */
-export const RADAR_EXA_PARAMETER = '_radar_exa';
+export const RADAR_EXA_PARAMETER = 'radar_exa';
 
 /**
  * The Radar API's hold on a workspace's own Exa key (PUT / DELETE /radar/settings/exa-key inside a workspace, and
```

## Red

```
 ❯ lib/stacks/radar-exa-parameter.test.ts (12 tests | 1 failed | 11 skipped) 2393ms
   ❯ voc-radar-api (6)
     × names the workspace key as the code builds it 3ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > names the workspace key as the code builds it
AssertionError: expected 'radar_exa' to be '_radar_exa' // Object.is equality
Expected: "_radar_exa"
Received: "radar_exa"
 ❯ lib/stacks/radar-exa-parameter.test.ts:74:33
     74|     expect(RADAR_EXA_PARAMETER).toBe(sourceStringConstant('RADAR_EXA_N…
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > names the workspace key as the code builds it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > names the workspace key as the code builds it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > names the workspace key as the code builds it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **tests_item**: RADAR_EXA_PARAMETER equals workspace_ids.py's RADAR_EXA_NAME.
- **real_path**: the item's own code (`lib/utils/workspace-secrets.ts`), in the CDK app's own synth, each function's role and environment read from the template.
- **fails_on_break**: with the break above, the test is red at its own `expect` (Red).
- **not_tautology**: the expected values are the test's literals, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep.
- **runs_in_gate**: an `it` of a `describe` in its suite's vitest files, with no skip.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test unchanged, its Break refitted (the same changed lines); taken for voc-eval2 (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.488.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
