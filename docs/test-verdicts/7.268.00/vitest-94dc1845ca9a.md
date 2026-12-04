---
item: 7.268.00
test: voc-datalake/lib/stacks/api-stack-mcp-global.test.ts::MCP token API IAM > writes only the global token partition, and reads project META and claims only to check a pin
digest: e88ae0ca11573095a4ac7556f4f001c555f25c630bc5273af21b51e87bfc56c6
verdict: ACCEPT
evaluator: voc-eval/186
author: voc-mp-d/author
sha: e6235f5dd
tree: 97cf2d1154b6641e3d4121f4e38fa6afabfbc1f3
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An MCP credential's pin is checked in the workspace it is made in, and a workspace credential acts only while its workspace is active: the MCP endpoint's role reads only a workspace META's status, and the token API's reads a project's META (the deployment's or a workspace's) and its claim, with no Query, Scan or wildcard key.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-mcp-global.test.ts -t '^MCP token API IAM > writes only the global token partition, and reads project META and claims only to check a pin$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at e6235f5dd, the carry's base.

## Break

The token API's role is not granted a workspace project's META for the pin.

```diff
diff --git a/voc-datalake/lib/stacks/global-mcp.ts b/voc-datalake/lib/stacks/global-mcp.ts
--- a/voc-datalake/lib/stacks/global-mcp.ts
+++ b/voc-datalake/lib/stacks/global-mcp.ts
@@ -218,7 +218,6 @@
     // The pin check reads one project's META through the shared access gate: the deployment's, or (3h-S9) the
     // workspace's the credential is made in, and, for the named refusal, the workspace's the pin's project lives in.
     role.addToPolicy(leadingKeys(projectsTable, ['GetItem'], 'StringLike', 'PROJECT#*'));
-    role.addToPolicy(leadingKeys(projectsTable, ['GetItem'], 'StringLike', PIN_WORKSPACE_PROJECT_PARTITION));
     // Where a refused pin's project lives: its id's claim (`PROJECT_ID#{id}` / `CLAIM`, deployment-wide by design),
     // read for its workspace id only (lambda/shared/ws_repo.py `project_claim`).
     grantWorkspaceAttributeRead(role, projectsTable, PROJECT_CLAIM_READ_ATTRIBUTES, PROJECT_CLAIM_PARTITIONS);
```

## Red

```
     × writes only the global token partition, and reads project META and claims only to check a pin 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 22 skipped (23)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/api-stack-mcp-global.test.ts > MCP token API IAM > writes only the global token partition, and reads project META and claims only to check a pin
AssertionError: expected { …(3) } to strictly equal { …(4) }
- Expected
+ Received
-   "{\"ForAllValues:StringLike\":{\"dynamodb:LeadingKeys\":[\"WS#ws_??????????????????????????#PROJECT#*\"]}}": [
-     "dynamodb:GetItem",
-   ],
 ❯ lib/stacks/api-stack-mcp-global.test.ts:215:25
```

The failure is the test's own expectation, shown above.

## Green

After `global-mcp.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/stacks/api-stack-mcp-global.test.ts > MCP token API IAM > writes only the global token partition, and reads project META and claims only to check a pin 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ lib/stacks/api-stack-mcp-global.test.ts > MCP token API IAM > writes only the global token partition, and reads project META and claims only to check a pin 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

```
 ✓ lib/stacks/api-stack-mcp-global.test.ts > MCP token API IAM > writes only the global token partition, and reads project META and claims only to check a pin 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 22 skipped (23)
```

## Reasons

- **Tests the item.** Writes only the global token partition, and reads project META and claims only to check a pin.
- **Real path.** The real stacks synthesised (lib/stacks/global-mcp.ts through the API stack) and their IAM statements read from the template; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the token API's role is not granted a workspace project's META for the pin), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
