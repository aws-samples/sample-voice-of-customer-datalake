---
item: 7.322.00
test: voc-datalake/lib/stacks/design-capture.test.ts::voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b)
digest: 98b5a9bb90f1a58ef79d637c9b8034cb02290e34e96e835f6a08830798346cf0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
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

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged), with vitest; `--reporter=verbose` was added to show the passing line. The author's tree was
not edited.

## Break

The capture role may put anything under a workspace's design prefix, not only its previews and icons. In the
scratch tree:

```diff
--- a/voc-datalake/lib/stacks/design-capture.ts
+++ b/voc-datalake/lib/stacks/design-capture.ts
@@ -1,1 +1,1 @@
-      rawDataBucket.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${LOGO_PREVIEW_NAME}*`),
-      rawDataBucket.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${DESIGN_ICONS_NAME}*`),
+      rawDataBucket.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}*`),
```

## Red

```
   → expected [ …(3) ] to strictly equal [ …(4) ]
 FAIL  lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b)
AssertionError: expected [ …(3) ] to strictly equal [ …(4) ]
- Expected
+ Received
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b) 4ms
Test Files  1 passed (1)
Tests  1 passed | 10 skipped (11)
```

```
✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b) 18ms
Test Files  1 passed (1)
Tests  1 passed | 10 skipped (11)
```

```
✓ lib/stacks/design-capture.test.ts > voc-design-capture in VocIngestionStack > may PUT a workspace's reference preview and icons under one workspace id only (part 2b) 5ms
Test Files  1 passed (1)
Tests  1 passed | 10 skipped (11)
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
