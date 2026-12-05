---
item: 7.268.00
test: voc-datalake/lib/stacks/api-stack-mcp-global.test.ts::MCP token API IAM > writes only the global token partition, and reads project META and claims only to check a pin
digest: aae5ec573a2183d60c7f342e198eb287a318bb21e90b510077d774a4dc2da9e2
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-d/author
sha: 1af767042
tree: 2b36955e7a57b90a4eca4fec87a497811e3b4539
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Connect page's mint and the OAuth consent's approval say why a pin was refused, read by the answer's code: a 400 carrying `pin_elsewhere` says the project is not in this workspace and where to make the credential, a 404 carrying `pin_not_found` says the project was not found (the same for a missing one and one out of sight); any other 400 or 404 (the workspace's own among them) keeps the generic failure.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-mcp-global.test.ts -t '^MCP token API IAM > writes only the global token partition, and reads project META and claims only to check a pin$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's tree (the `tree` above); re-recorded at 1af767042 on the five's landing tree (2b36955e): its file or a fixture it reads changed. The author's tree was not edited.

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
     × writes only the global token partition, and reads project META and claims only to check a pin 7ms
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
