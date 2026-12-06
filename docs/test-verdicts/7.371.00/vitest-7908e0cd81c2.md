---
item: 7.371.00
test: voc-datalake/lib/stacks/core-stack.test.ts::the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket
digest: 4994c6c3dfc98988b9d03ee4204786b0a7122a2bee2ab56f74fbc81b7a0f9e0d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 6aea60dc27e9221ffe66262a893c7d8ee548f02f
tree: b426de21797f88623dae38c464adb8a26f144653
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
index 3f8fcd1fa..a6c6bd4e6 100644
--- a/voc-datalake/lib/stacks/core-stack.ts
+++ b/voc-datalake/lib/stacks/core-stack.ts
@@ -566,7 +566,7 @@ export class VocCoreStack extends VocStack {
     // A workspace's own logo (7.313.00's ws/{ws}/company-context/design/, 3h-S7's data item): the same shape under
     // one workspace id's prefix (`?` x 26, never `*`), so a workspace's prototype carries its own logo. Which
     // workspace's a job reads only the code holds (shared/company_logo.py `logo_keys`: its own prefix, decision 1).
-    const companyLogoKeys = ['', `ws/${WORKSPACE_ID_PATTERN}/`].flatMap((scope) => COMPANY_LOGO_EXTENSIONS.map(
+    const companyLogoKeys = ['', `ws/${WORKSPACE_ID_PATTERN}/`, `ws/${WORKSPACE_ID_PATTERN}/*/`].flatMap((scope) => COMPANY_LOGO_EXTENSIONS.map(
       (extension) => this.rawDataBucket.arnForObjects(`${scope}company-context/design/logo_????????????.${extension}`)));
     this.companyLogoReadPolicy = new iam.ManagedPolicy(this, 'CompanyLogoReadPolicy', {
       description: 'Read the uploaded company logo objects of the raw data bucket (docs/company-context.md)',
```

## Red

The test file run on this break (1 of 56 red, this one); its failure, at its own expectation:

```
 FAIL  lib/stacks/core-stack.test.ts > the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket
AssertionError: expected [ …(9) ] to strictly equal [ …(6) ]

- Expected
+ Received

@@ -49,10 +49,52 @@
            "Fn::GetAtt": [
              "RawDataBucket57F26C03",
              "Arn",
            ],
          },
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
+     "Fn::Join": [
+       "",
+       [
+         {
+           "Fn::GetAtt": [
+             "RawDataBucket57F26C03",
+             "Arn",
+           ],
+         },
+         "/ws/ws_??????????????????????????/*/company-context/design/logo_????????????.webp",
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
          "/ws/ws_??????????????????????????/company-context/design/logo_????????????.jpg",
        ],
      ],
    },
    {

 ❯ lib/stacks/core-stack.test.ts:1474:37
    1472|     // Review (7.00.00): `logo_????????????.*` let `*` cross `/`; one …
    1473|     // 3h-S7's data item: and the same under one workspace id's prefix…
    1474|     expect(statements[0]?.Resource).toStrictEqual(['', `ws/ws_${'?'.re…
       |                                     ^
    1475|       ['jpg', 'png', 'webp'].map((extension) => ({ 'Fn::Join': ['', [
    1476|         expect.anything(), `/${scope}company-context/design/logo_?????…


 Test Files  1 failed (1)
      Tests  1 failed | 55 passed (56)
```

## Green

Three runs of the command above after restoring the file (byte-equal), one at a time (Node 22.23.4 on this machine's
PATH; the engines pin asks for 24, which only the session's shim provides).

```
 ↓ lib/stacks/core-stack.test.ts > raw bucket scratch copies (DATA-4) > expire scratch/ claim-checks a failed workflow left behind
 ✓ lib/stacks/core-stack.test.ts > the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket 791ms
 Test Files  1 passed (1)
      Tests  1 passed | 55 skipped (56)
```

```
 ↓ lib/stacks/core-stack.test.ts > raw bucket scratch copies (DATA-4) > expire scratch/ claim-checks a failed workflow left behind
 ✓ lib/stacks/core-stack.test.ts > the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket 765ms
 Test Files  1 passed (1)
      Tests  1 passed | 55 skipped (56)
```

```
 ↓ lib/stacks/core-stack.test.ts > raw bucket scratch copies (DATA-4) > expire scratch/ claim-checks a failed workflow left behind
 ✓ lib/stacks/core-stack.test.ts > the company logo read policy > grants only s3:GetObject on the uploaded logo objects of the raw bucket 761ms
 Test Files  1 passed (1)
      Tests  1 passed | 55 skipped (56)
```

## Reasons

The synthesized core stack's CompanyLogoReadPolicy must hold exactly s3:GetObject on the uploaded logo's exact keys (`logo_` plus 12 `?`, three extensions), the deployment's and one workspace id's (`ws/ws_` plus 26 `?`), and nothing else. Its expected resources are its own literals. Red on this break: the policy also reaches `ws/<id>/*/…`, a wider path. Granting no workspace logo (L6) turns it red too. IAM reaches every workspace's logo by design, and the code keeps a job to its own (L1). (Plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here; voc-eval3's 03:35, 03:49 lines in voc-lead.md.)
