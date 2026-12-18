---
item: 7.321.00
test: voc-datalake/lib/stacks/api-stack-lambda-iam.test.ts::the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b)
digest: d4d1790525d2879403ae585a91209decd646409ea2548af7c6cfd284398d6dde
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

Company context per workspace, part 2b, its second slice, behind the projects' switch (`RESOLVE`): a workspace's
own Figma and GitHub tokens.
- `PUT /settings/design-system/integrations` joins `CONTEXT_ROUTES` (the workspace's admins, role read fresh, never
  delegated): in a workspace it reads and writes the workspace's own parameter, `{prefix}/{ws}/credentials/_design_tools`
  (a SecureString under the deployment key; no plugin id names it, the plugins' listing leaves it out, and the hard
  delete's sweep of the credentials path takes it). Only a change is written, and recorded first in `AUDIT#WS#{ws}`
  (kind `design_tool_tokens`, the fields changed, never a value).
- Each scope reads only its own tokens: the design system's view (whether each is set) and the reference worker, a
  workspace's never the deployment's secret nor another workspace's. Figma references are allowed in a workspace
  (`WORKSPACE_REFUSED_KINDS` is `{website}` alone).
- The settings role gets `ssm:GetParameter` and `PutParameter` on that one name under one workspace id, with KMS
  through SSM, and no delete.
- With the switch off, the deployment's secret, as before.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-lambda-iam.test.ts -t '^the settings Lambda can test models and read their quotas > reads and writes a workspace'"'"'s design-tool tokens parameter only, never a plugin'"'"'s, and deletes none \(part 2b\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The settings role's SSM grant names every credential under a workspace's path, not only its design-tool tokens. In
the scratch tree:

```diff
diff --git a/voc-datalake/lib/utils/workspace-secrets.ts b/voc-datalake/lib/utils/workspace-secrets.ts
index aefbdd808..6f2296b67 100644
--- a/voc-datalake/lib/utils/workspace-secrets.ts
+++ b/voc-datalake/lib/utils/workspace-secrets.ts
@@ -126,7 +126,7 @@
 export function grantWorkspaceDesignToolsReadWrite(
   stack: cdk.Stack, role: iam.Role, prefixedBasePath: string, kmsKey: kms.IKey,
 ): Record<string, string> {
-  const designTools = credentialsArn(stack, prefixedBasePath, DESIGN_TOOLS_PARAMETER);
+  const designTools = credentialsArn(stack, prefixedBasePath, '*');
   role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:GetParameter', 'ssm:PutParameter'], resources: [designTools] }));
   role.addToPolicy(keyThroughSsm(stack, kmsKey, ['kms:Decrypt', 'kms:Encrypt'], [designTools]));
   // No cdk-nag acknowledgement: the name has no `*` (only the workspace id's `?`), so IAM5 reports none.
```

## Red

```
 ❯ lib/stacks/api-stack-lambda-iam.test.ts (108 tests | 1 failed | 107 skipped) 1280ms
   ❯ the settings Lambda can test models and read their quotas (9)
     × reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 107 skipped (108)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/api-stack-lambda-iam.test.ts > the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b)
AssertionError: expected '{"Fn::Join":["",["arn:",{"Ref":"AWS::…' to contain '/ws_??????????????????????????/creden…'
Expected: "/ws_??????????????????????????/credentials/_design_tools""
Received: "{"Fn::Join":["",["arn:",{"Ref":"AWS::Partition"},":ssm:us-east-1:111111111111:parameter/voc/ws/ws_??????????????????????????/credentials/*"]]}"
 ❯ lib/stacks/api-stack-lambda-iam.test.ts:582:30
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b) 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

```
 ✓ lib/stacks/api-stack-lambda-iam.test.ts > the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 107 skipped (108)
```

## Reasons

- **tests_item**: the settings role has one SSM statement, `GetParameter` and `PutParameter` (no delete), on
  `/ws_{26 ?}/credentials/_design_tools` alone, never `credentials/*`, and the Lambda is handed the parameters'
  prefix and key.
- **real_path**: the API stack's own synthesized template (`apiTemplate()`), the settings role's statements and the
  settings function's environment read from it, so the grant in `workspace-secrets.ts` and its wiring in
  `api-data-lambdas.ts` are what is measured.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected actions, the 26-character workspace pattern and the refused `credentials/*` are the
  test's literals; the name is held to the Python code's `DESIGN_TOOLS_NAME` by the file's next test.
- **stable_3x**: three green runs, each alone. A synth in process: no clock, network or AWS call.
- **runs_in_gate**: an `it` in `lib/stacks/`, under the cdk suite's include, with no skip or only.
- **Re-recorded** by voc-eval3/1: Re-recorded at d53a7e6e4 (7.360.00 added a describe block to this file, which moved the digest; the test itself is unchanged): the verdict's own break, remade with a real hunk header on today's line, red at its expectation, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 10's frozen 6aea60dc2 (voc-mp-g's 7.370.00 to 7.372.00 edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.321.00, taken for voc-eval3/1 (voc-eval's 21:05 and the Mac's 21:06, which gave voc-eval2 the moved CDK vitest): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
