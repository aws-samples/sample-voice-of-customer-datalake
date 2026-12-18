---
item: 7.322.00
test: voc-datalake/lib/stacks/design-capture.test.ts::voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b)
digest: 03b537f45c5631b9ed735c5e2233be1f059e782c020fcdc8cec8e93000f0ab27
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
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

Company context per workspace, part 2b, its third slice, behind the projects' switch (`RESOLVE`): a workspace's website
references and its repository references' logo render, read, stored and recorded by voc-design-capture in the
workspace the event names.
- A workspace's website reference is added and refreshed there (nothing of the design system is refused in a
  workspace any more): its capture's event names the request's workspace (`workspace_payload`, from the resolved
  membership).
- The capture reads the reference in that scope only (another scope's id reads as none, and the event is skipped),
  stores its logo preview and icons under the workspace's `ws/{ws}/company-context/design/`, and records the outcome
  on the workspace's row. The repository logo's render event names the scope too, and the render reads, stores and
  writes there.
- A design worker's Bedrock calls and log lines are counted to the event's scope (`attributed_event_scope`; a
  malformed field: to no one).
- The capture role may put one workspace id's `logo_preview_*` and `icons_*`, and read and update its design-system
  partition (`StringLike`, one id in the pattern).
- With the switch off, the deployment's references, as before.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/design-capture.test.ts -t '^voc-design-capture in VocIngestionStack > may PUT a workspace'"'"'s reference preview and icons under one workspace id only \(part 2b\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The capture role may put anything under a workspace's design prefix, not only its previews and icons. In the
scratch tree:

```diff
diff --git a/voc-datalake/lib/stacks/design-capture.ts b/voc-datalake/lib/stacks/design-capture.ts
index 1928310a5..a0c61bd60 100644
--- a/voc-datalake/lib/stacks/design-capture.ts
+++ b/voc-datalake/lib/stacks/design-capture.ts
@@ -117,8 +117,7 @@
     actions: ['s3:PutObject'],
     resources: [
       rawDataBucket.arnForObjects(`${LOGO_PREVIEW_PREFIX}*`), rawDataBucket.arnForObjects(`${DESIGN_ICONS_PREFIX}*`),
-      rawDataBucket.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${LOGO_PREVIEW_NAME}*`),
-      rawDataBucket.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${DESIGN_ICONS_NAME}*`),
+      rawDataBucket.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}*`),
     ],
   }));
   kmsKey.grantEncryptDecrypt(role);
```

## Red

```
 ❯ lib/stacks/design-capture.test.ts (12 tests | 1 failed | 11 skipped) 443ms
   ❯ voc-design-capture in VocIngestionStack (11)
     × may PUT a workspace's reference preview and icons under one workspace id only (part 2b) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b)
AssertionError: expected [ …(3) ] to strictly equal [ …(4) ]
- Expected
+ Received
-   "ws/ws_??????????????????????????/company-context/design/icons_*",
-   "ws/ws_??????????????????????????/company-context/design/logo_preview_*",
+   "ws/ws_??????????????????????????/company-context/design/*",
 ❯ lib/stacks/design-capture.test.ts:112:87
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **tests_item**: the capture role's one S3 put names exactly four object paths under company-context: the
  deployment's `logo_preview_*` and `icons_*`, and the same two under `ws/{one id}/company-context/design/`, never a
  whole prefix.
- **real_path**: the ingestion stack's own synthesized template, the capture role's statements read from it, so the
  grant in `design-capture.ts` is what is measured.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected paths are built from the test's literal 26-character pattern and the stack's
  exported prefixes, sorted, and compared exactly.
- **stable_3x**: three green runs, each alone. A synth in process: no clock, network or AWS call.
- **runs_in_gate**: an `it` in `lib/stacks/`, under the cdk suite's include, with no skip or only.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-eval's 23:01 split of 7.613.00's records at ab80989d4 (the CDK synth support moved).
