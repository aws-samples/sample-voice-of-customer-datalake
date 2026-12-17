---
item: 7.320.00
test: voc-datalake/lib/stacks/memory-agents-stack.test.ts::memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b)
digest: c354e5c87c05830942f6264c9d3de95338d2ed60e43ca11d197555267920d7bc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 3be05141f
tree: 18f39ddace977cf0a5db1600c734ace68f01ac34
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

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The settings role may delete anything under a workspace's design prefix, not only its read copies. In the scratch
tree:.

```diff
diff --git a/voc-datalake/lib/stacks/api-data-lambdas.ts b/voc-datalake/lib/stacks/api-data-lambdas.ts
--- a/voc-datalake/lib/stacks/api-data-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-data-lambdas.ts
@@ -504,7 +504,7 @@
   // `ws/{ws}/company-context/design/` (one id in the pattern). Nothing else under either is deleted (keep-all).
   grantWorkspaceVersionDeletes(rawDataBucket, settingsRole, [
     `${LOGO_PREVIEW_PREFIX}*`, `${DESIGN_ICONS_PREFIX}*`,
-    `${WORKSPACE_DESIGN_PREFIX}${LOGO_PREVIEW_NAME}*`, `${WORKSPACE_DESIGN_PREFIX}${DESIGN_ICONS_NAME}*`,
+    `${WORKSPACE_DESIGN_PREFIX}*`,
   ]);
   // A tenant workspace's design objects (company context per workspace, part 2a): read and put under its own
   // `ws/{ws}/company-context/design/`, the keys the code builds from the resolved workspace (lambda/shared/
```

## Red

```
     × settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 56 skipped (57)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/memory-agents-stack.test.ts > memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b)
AssertionError: expected '[{"Fn::ImportValue":"TestDeps:Exports…' to contain '"/ws/ws_??????????????????????????/co…'
 ❯ lib/stacks/memory-agents-stack.test.ts:510:31
```

## Green

After `api-data-lambdas.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/memory-agents-stack.test.ts > memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/memory-agents-stack.test.ts > memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/memory-agents-stack.test.ts > memory + agents APIs (VocApiStack) > settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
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
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries moved this test's digest and the code the recorded break changed): the break remade on today's code (the same change to the same line), red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 12's frozen c59e10e5c (M3s-4 to M3s-6 edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its expectation, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.320.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's run-row pair (at 3be05141f, tree 18f39dda), for its own evaluator, voc-eval2: train carry of voc-mp-d's run-row pair edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
