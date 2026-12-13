---
item: 7.268.00
test: voc-datalake/lib/stacks/api-stack-mcp-global.test.ts::MCP token API IAM > writes only the global token partition, and reads project META and claims only to check a pin
digest: 0b3e5f6ae0ce42879303726c068c4e6f09ff9eeb725bdaacc3e19365549f51d8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

The token API's role is not granted a workspace project's META for the pin.

```diff
diff --git a/voc-datalake/lib/stacks/global-mcp.ts b/voc-datalake/lib/stacks/global-mcp.ts
--- a/voc-datalake/lib/stacks/global-mcp.ts
+++ b/voc-datalake/lib/stacks/global-mcp.ts
@@ -236,7 +236,6 @@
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
 ❯ lib/stacks/api-stack-mcp-global.test.ts:227:25
```

## Green

After the file was copied back and compared byte-identical:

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
- **Judged again** by voc-eval2/1 on tree 6d50bd37 at 3a35cad73 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 045d780a at b9d92a780 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.268.00, taken for voc-eval3/1 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
