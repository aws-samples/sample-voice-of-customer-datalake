---
item: 7.371.00
test: voc-datalake/lib/stacks/core-stack.test.ts::the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket
digest: 09dbc27d398e221a25789ac6515c0141852539914a9357fa9ca0c661ae968b5a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

A workspace's prototype draft reads its own design system and company logo (3h-S7's data item, docs/multi-workspace.md's project plan).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-stack.test.ts -t '^the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket$'
```

Every run below is this command with `--reporter=verbose` appended: vitest's default reporter prints no line for a
fast passing test when its output is not a terminal, and the verbose one prints each test's line; it changes nothing
of what runs. The red run is the test files' whole run on the break (the same suite, no `-t`).

## Break

The logo read policy also grants `ws/<id>/*/company-context/design/logo_…`: a third scope in `lib/stacks/core-stack.ts`'s `companyLogoKeys`. In my scratch tree at train 10's frozen sha (6aea60dc2, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lib/stacks/core-stack.ts b/voc-datalake/lib/stacks/core-stack.ts
--- a/voc-datalake/lib/stacks/core-stack.ts
+++ b/voc-datalake/lib/stacks/core-stack.ts
@@ -587,6 +587,8 @@
         `company-context/design/logo_????????????.${extension}`)),
       ...COMPANY_LOGO_EXTENSIONS.map((extension) => this.rawDataBucket.arnForObjects(
         `ws/${WORKSPACE_ID_PATTERN}/company-context/design/logo_????????????.${extension}`)),
+      ...COMPANY_LOGO_EXTENSIONS.map((extension) => this.rawDataBucket.arnForObjects(
+        `ws/${WORKSPACE_ID_PATTERN}/*/company-context/design/logo_????????????.${extension}`)),
     ];
     this.companyLogoReadPolicy = new iam.ManagedPolicy(this, 'CompanyLogoReadPolicy', {
       description: 'Read the uploaded company logo objects of the raw data bucket (docs/company-context.md)',
```

## Red

```
 ❯ lib/stacks/core-stack.test.ts (57 tests | 1 failed | 56 skipped) 711ms
   ❯ the company logo read policy (1)
     × grants only s3:GetObject on the uploaded logo objects of the raw bucket 709ms
 Test Files  1 failed (1)
      Tests  1 failed | 56 skipped (57)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/core-stack.test.ts > the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket
AssertionError: expected [ …(9) ] to strictly equal [ …(6) ]
- Expected
+ Received
+         "/ws/ws_??????????????????????????/*/company-context/design/logo_????????????.jpg",
+       ],
+     ],
+   },
+   {
+     "Fn::Join": [
+       "",
+       [
+         {
+           "Fn::GetAtt": [
+             "RawDataBucket57F26C03",
+             "Arn",
+           ],
+         },
+         "/ws/ws_??????????????????????????/*/company-context/design/logo_????????????.png",
+       ],
+     ],
+   },
+   {
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/core-stack.test.ts > the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket 681ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
 ✓ lib/stacks/core-stack.test.ts > the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket 661ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

```
 ✓ lib/stacks/core-stack.test.ts > the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket 668ms
 Test Files  1 passed (1)
      Tests  1 passed | 56 skipped (57)
```

## Reasons

The synthesized core stack's CompanyLogoReadPolicy must hold exactly s3:GetObject on the uploaded logo's exact keys (`logo_` plus 12 `?`, three extensions), the deployment's and one workspace id's (`ws/ws_` plus 26 `?`), and nothing else. Its expected resources are its own literals. Red on this break: the policy also reaches `ws/<id>/*/…`, a wider path. Granting no workspace logo (L6) turns it red too. IAM reaches every workspace's logo by design, and the code keeps a job to its own (L1). (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator (voc-eval3), at the Mac's 20:57 split: a later carry (voc-mp-g's S7 stack) moved this test's digest and rewrote the lines its earlier Break named (the pin form lookup grant now in lib/utils/workspace-resolution-grants.ts; the logo keys written out per scope). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.371.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
