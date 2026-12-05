---
item: 7.320.00
test: voc-datalake/lib/stacks/memory-agents-stack.test.ts::memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b)
digest: 3ff0a42ec40c6e305bedc0b4f5fd0212612a101b3214a563dc80522c7c6e5d10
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

Company context per workspace, part 2b, its first slice, behind the projects' switch (`RESOLVE`).
- A workspace admin's archive of one of its own design references also deletes that reference's read copies (its logo
  previews, the sanitised SVG, its copied icons; every version) under the workspace's own
  `ws/{ws}/company-context/design/`, never the deployment's or another workspace's copies under the same id, nor the
  upload; and records it in the workspace's audit (`AUDIT#WS#{ws}`, kind `design_reference_copies`).
- S3 refusing the delete answers 503 with the row archived (safe to repeat). Since 7.323.00 the workspace's record is
  written before the delete, so the attempt is recorded.
- The settings role's one version-delete statement names `logo_preview_*` and `icons_*` under one workspace id, beside
  the deployment's.
- With the switch off, the deployment's archive, as before.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/memory-agents-stack.test.ts -t '^memory \+ agents APIs \(VocApiStack\) > settings API: a workspace'"'"'s archive deletes its own previews and icons only, each in one workspace \(part 2b\)$'
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged), with vitest; `--reporter=verbose` was added to show the passing line. The author's tree was
not edited.

## Break

The settings role may delete anything under a workspace's design prefix, not only its read copies. In the scratch
tree:

```diff
--- a/voc-datalake/lib/stacks/api-data-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-data-lambdas.ts
@@ -1,1 +1,1 @@
-    `${WORKSPACE_DESIGN_PREFIX}${LOGO_PREVIEW_NAME}*`, `${WORKSPACE_DESIGN_PREFIX}${DESIGN_ICONS_NAME}*`,
+    `${WORKSPACE_DESIGN_PREFIX}*`,
```

## Red

```
   → expected '[{"Fn::ImportValue":"TestDeps:Exports…' to contain '"/ws/ws_??????????????????????????/co…'
 FAIL  lib/stacks/memory-agents-stack.test.ts > memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b)
AssertionError: expected '[{"Fn::ImportValue":"TestDeps:Exports…' to contain '"/ws/ws_??????????????????????????/co…'
Expected: ""/ws/ws_??????????????????????????/company-context/design/logo_preview_*""
Received: "[{"Fn::ImportValue":"TestDeps:ExportsOutputFnGetAttRawData202C7BD0Arn8CA41795"},{"Fn::Join":["",[{"Fn::ImportValue":"TestDeps:ExportsOutputFnGetAttRawData202C7BD0Arn8CA41795"},"/company-context/design/icons_*"]]},{"Fn::Join":["",[{"Fn::ImportValue":"TestDeps:ExportsOutputFnGetAttRawData202C7BD0Arn8CA41795"},"/company-context/design/logo_preview_*"]]},{"Fn::Join":["",[{"Fn::ImportValue":"TestDeps:ExportsOutputFnGetAttRawData202C7BD0Arn8CA41795"},"/ws/ws_??????????????????????????/company-context/design/*"]]}]"
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/memory-agents-stack.test.ts > memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b) 8ms
Test Files  1 passed (1)
Tests  1 passed | 52 skipped (53)
```

```
✓ lib/stacks/memory-agents-stack.test.ts > memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b) 20ms
Test Files  1 passed (1)
Tests  1 passed | 52 skipped (53)
```

```
✓ lib/stacks/memory-agents-stack.test.ts > memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b) 13ms
Test Files  1 passed (1)
Tests  1 passed | 52 skipped (53)
```

## Reasons

- **tests_item**: the settings role's one S3 delete statement names `ws/{one id}/company-context/design/logo_preview_*`
  and `.../icons_*`, never the workspace's whole design prefix and never `ws/*`.
- **real_path**: the API stack's own synthesized template (`synthApi()`, now with cdk.json's committed feature flags, as
  every deploy synthesizes), its SettingsLambdaRole's statements read by `statementsOfRole`, so the grant in
  `api-data-lambdas.ts` is what is measured.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected patterns are built from the test's literal names and `WORKSPACE_DESIGN_PREFIX`, the
  prefix the Python code's `design_prefix` is held to (core-buckets.test.ts); the refused ones are literals.
- **stable_3x**: three green runs, each alone. A synth in process: no clock, network or AWS call.
- **runs_in_gate**: an `it` in `lib/stacks/`, under the cdk suite's include, with no skip or only.
