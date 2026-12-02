---
item: 7.233.00
test: voc-datalake/lambda/stream/src/tools/source-runs.test.ts::readSourceRun > reads a verified member's workspace runs, never the deployment's or another workspace's (B slice 1)
digest: 8458177cdd98261955b390acacd11dfaf00e5f58f53415d2808b634a036e494d
verdict: ACCEPT
evaluator: voc-eval/141
author: voc-mp-d/author
sha: 4554281b7
tree: 384e63114e3e9f45438a7bcb01c8819bb9ca853c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace the assistant's `search_feedback` and `get_source_run` read that workspace's own rows (`WS#{ws}#DATE#…`, `WS#{ws}#FEEDBACK#…`, `WS#{ws}#SOURCE_RUN#…`), only for a caller verified a member of it: in the chat the run's session owner, in a plan step the approver's membership checked when a read tool first asks. A named workspace nobody verified, a platform admin who is not a member too, is refused and reads nothing; with no workspace named the deployment's rows are read as before. The keys match shared/'s builders (one cases file for both runtimes), and the plan-step role's workspace read is one GetItem held to `WS#*` and pk, sk, role and status.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/tools/source-runs.test.ts -t '^readSourceRun > reads a verified member'"'"'s workspace runs, never the deployment'"'"'s or another workspace'"'"'s \(B slice 1\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `schemas` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4554281b7, the carry's base.

## Break

readSourceRun reads the deployment's run partition in a workspace.

```diff
diff --git a/voc-datalake/lambda/stream/src/tools/source-runs.ts b/voc-datalake/lambda/stream/src/tools/source-runs.ts
--- a/voc-datalake/lambda/stream/src/tools/source-runs.ts
+++ b/voc-datalake/lambda/stream/src/tools/source-runs.ts
@@ -25,7 +25,7 @@
   executionId?: string,
   workspace?: string,
 ): Promise<Record<string, unknown> | undefined> {
-  const pk = sourceRunPartition(workspace, source);
+  const pk = sourceRunPartition(undefined, source);
   if (executionId !== undefined) {
     const result = await docClient.send(new GetCommand({ TableName: tableName, Key: { pk, sk: executionId } }));
     return asRow(result.Item);
```

## Red

```
     × reads a verified member's workspace runs, never the deployment's or another workspace's (B slice 1) 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/tools/source-runs.test.ts > readSourceRun > reads a verified member's workspace runs, never the deployment's or another workspace's (B slice 1)
AssertionError: expected GetCommand{ …(6) } to match object { input: { Key: { …(2) } } }
- Expected
+ Received
- {
+ GetCommand {
-       "pk": "WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SOURCE_RUN#s3_import",
+       "pk": "SOURCE_RUN#s3_import",
 ❯ src/tools/source-runs.test.ts:22:25
```

The failure is the test's own expectation, shown above.

## Green

After `source-runs.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/tools/source-runs.test.ts > readSourceRun > reads a verified member's workspace runs, never the deployment's or another workspace's (B slice 1) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/tools/source-runs.test.ts > readSourceRun > reads a verified member's workspace runs, never the deployment's or another workspace's (B slice 1) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/tools/source-runs.test.ts > readSourceRun > reads a verified member's workspace runs, never the deployment's or another workspace's (B slice 1) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Reads a verified member's workspace runs, never the deployment's or another workspace's (B slice 1).
- **Real path.** The real tools (`search_feedback`, `get_source_run`), `readWorkspaceOf` and the read scopes, the chat run (`runAssistant` over a parsed Lambda event) and the plan step (`runPlanStep`), the date scan, the by-id lookup, `readSourceRun` and the key builders; only the DynamoDB client, the domain API, Bedrock and the membership read are fakes that answer as they do.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (readSourceRun reads the deployment's run partition in a workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
