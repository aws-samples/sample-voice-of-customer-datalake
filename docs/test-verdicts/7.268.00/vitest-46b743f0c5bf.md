---
item: 7.268.00
test: voc-datalake/lib/stacks/api-stack-mcp-global.test.ts::MCP token API IAM > adds no Query, Scan or wildcard key for the pin
digest: 9ed43b241b15b891fbae40e0d6c109e20e8454adf5a6afb7d8946e44ad472ba5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-stack-mcp-global.test.ts -t '^MCP token API IAM > adds no Query, Scan or wildcard key for the pin$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's tree (the `tree` above); re-recorded at 1af767042 on the five's landing tree (2b36955e): its file or a fixture it reads changed. The author's tree was not edited.

## Break

The token API's pin read of a workspace project's META is granted Query too.

```diff
diff --git a/voc-datalake/lib/stacks/global-mcp.ts b/voc-datalake/lib/stacks/global-mcp.ts
--- a/voc-datalake/lib/stacks/global-mcp.ts
+++ b/voc-datalake/lib/stacks/global-mcp.ts
@@ -218,7 +218,7 @@
     // The pin check reads one project's META through the shared access gate: the deployment's, or (3h-S9) the
     // workspace's the credential is made in, and, for the named refusal, the workspace's the pin's project lives in.
     role.addToPolicy(leadingKeys(projectsTable, ['GetItem'], 'StringLike', 'PROJECT#*'));
-    role.addToPolicy(leadingKeys(projectsTable, ['GetItem'], 'StringLike', PIN_WORKSPACE_PROJECT_PARTITION));
+    role.addToPolicy(leadingKeys(projectsTable, ['GetItem', 'Query'], 'StringLike', PIN_WORKSPACE_PROJECT_PARTITION));
     // Where a refused pin's project lives: its id's claim (`PROJECT_ID#{id}` / `CLAIM`, deployment-wide by design),
     // read for its workspace id only (lambda/shared/ws_repo.py `project_claim`).
     grantWorkspaceAttributeRead(role, projectsTable, PROJECT_CLAIM_READ_ATTRIBUTES, PROJECT_CLAIM_PARTITIONS);
```

## Red

```
   → expected [ Array(2) ] to strictly equal [ 'dynamodb:GetItem' ]
 FAIL  lib/stacks/api-stack-mcp-global.test.ts > MCP token API IAM > adds no Query, Scan or wildcard key for the pin
AssertionError: expected [ Array(2) ] to strictly equal [ 'dynamodb:GetItem' ]
- Expected
+ Received
    236|     expect(actionsWithPrefix(pinReads, 'dynamodb:')).toStrictEqual(['d…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/api-stack-mcp-global.test.ts > MCP token API IAM > adds no Query, Scan or wildcard key for the pin 4ms
Test Files  1 passed (1)
Tests  1 passed | 22 skipped (23)
```

```
✓ lib/stacks/api-stack-mcp-global.test.ts > MCP token API IAM > adds no Query, Scan or wildcard key for the pin 4ms
Test Files  1 passed (1)
Tests  1 passed | 22 skipped (23)
```

```
✓ lib/stacks/api-stack-mcp-global.test.ts > MCP token API IAM > adds no Query, Scan or wildcard key for the pin 4ms
Test Files  1 passed (1)
Tests  1 passed | 22 skipped (23)
```

## Reasons

- **Tests the item.** Adds no Query, Scan or wildcard key for the pin.
- **Real path.** The real stacks synthesised (lib/stacks/global-mcp.ts through the API stack) and their IAM statements read from the template; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the token API's pin read of a workspace project's META is granted Query too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 6d50bd37 at 3a35cad73 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
