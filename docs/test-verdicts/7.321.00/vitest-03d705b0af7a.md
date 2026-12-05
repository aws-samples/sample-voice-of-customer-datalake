---
item: 7.321.00
test: voc-datalake/lib/stacks/api-stack-lambda-iam.test.ts::the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b)
digest: e244588e8d0a0a4bd560bdd129c6dabe6eee0829f7e734b6a44566e35b290da6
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

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged), with vitest; `--reporter=verbose` was added to show the passing line. The author's tree was
not edited.

## Break

The settings role's SSM grant names every credential under a workspace's path, not only its design-tool tokens. In
the scratch tree:

```diff
--- a/voc-datalake/lib/utils/workspace-secrets.ts
+++ b/voc-datalake/lib/utils/workspace-secrets.ts
@@ -1,1 +1,1 @@
-  const designTools = credentialsArn(stack, prefixedBasePath, DESIGN_TOOLS_PARAMETER);
+  const designTools = credentialsArn(stack, prefixedBasePath, '*');
```

## Red

```
   → expected '{"Fn::Join":["",["arn:",{"Ref":"AWS::…' to contain '/ws_??????????????????????????/creden…'
 FAIL  lib/stacks/api-stack-lambda-iam.test.ts > the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b)
AssertionError: expected '{"Fn::Join":["",["arn:",{"Ref":"AWS::…' to contain '/ws_??????????????????????????/creden…'
Expected: "/ws_??????????????????????????/credentials/_design_tools""
Received: "{"Fn::Join":["",["arn:",{"Ref":"AWS::Partition"},":ssm:us-east-1:111111111111:parameter/voc/ws/ws_??????????????????????????/credentials/*"]]}"
    530|     expect(ssm.map((s) => s.actions)).toStrictEqual([['ssm:GetParamete…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/api-stack-lambda-iam.test.ts > the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b) 8ms
Test Files  1 passed (1)
Tests  1 passed | 105 skipped (106)
```

```
✓ lib/stacks/api-stack-lambda-iam.test.ts > the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b) 17ms
Test Files  1 passed (1)
Tests  1 passed | 105 skipped (106)
```

```
✓ lib/stacks/api-stack-lambda-iam.test.ts > the settings Lambda can test models and read their quotas > reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b) 11ms
Test Files  1 passed (1)
Tests  1 passed | 105 skipped (106)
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
