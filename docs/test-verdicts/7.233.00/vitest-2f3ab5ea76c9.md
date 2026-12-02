---
item: 7.233.00
test: voc-datalake/lambda/stream/src/tools/feedback-scan.workspace.test.ts::the by-id lookup in a workspace > reads the workspace's own gsi4pk partition for the normalised id
digest: 89e3715e90b71e5ae1cb748025ff222f7804186dbc7ad08e5aa75680bed58260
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/tools/feedback-scan.workspace.test.ts -t '^the by-id lookup in a workspace > reads the workspace'"'"'s own gsi4pk partition for the normalised id$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `schemas` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4554281b7, the carry's base.

## Break

The by-id lookup reads the id as given, not lowercased.

```diff
diff --git a/voc-datalake/lambda/stream/src/tools/feedback-scan.ts b/voc-datalake/lambda/stream/src/tools/feedback-scan.ts
--- a/voc-datalake/lambda/stream/src/tools/feedback-scan.ts
+++ b/voc-datalake/lambda/stream/src/tools/feedback-scan.ts
@@ -301,7 +301,7 @@
         TableName: feedbackTable,
         IndexName: FEEDBACK_BY_ID_INDEX,
         KeyConditionExpression: 'gsi4pk = :fid',
-        ExpressionAttributeValues: { ':fid': feedbackIdPartition(workspace, feedbackId.toLowerCase().trim()) },
+        ExpressionAttributeValues: { ':fid': feedbackIdPartition(workspace, feedbackId.trim()) },
         Limit: 1,
       }),
     );
```

## Red

```
     × reads the workspace's own gsi4pk partition for the normalised id 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/tools/feedback-scan.workspace.test.ts > the by-id lookup in a workspace > reads the workspace's own gsi4pk partition for the normalised id
AssertionError: expected [ Array(1) ] to strictly equal [ Array(1) ]
- Expected
+ Received
-   "WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK#abc123",
+   "WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK#AbC123",
 ❯ src/tools/feedback-scan.workspace.test.ts:70:37
```

The failure is the test's own expectation, shown above.

## Green

After `feedback-scan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/tools/feedback-scan.workspace.test.ts > the by-id lookup in a workspace > reads the workspace's own gsi4pk partition for the normalised id 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/tools/feedback-scan.workspace.test.ts > the by-id lookup in a workspace > reads the workspace's own gsi4pk partition for the normalised id 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/tools/feedback-scan.workspace.test.ts > the by-id lookup in a workspace > reads the workspace's own gsi4pk partition for the normalised id 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Reads the workspace's own gsi4pk partition for the normalised id.
- **Real path.** The real tools (`search_feedback`, `get_source_run`), `readWorkspaceOf` and the read scopes, the chat run (`runAssistant` over a parsed Lambda event) and the plan step (`runPlanStep`), the date scan, the by-id lookup, `readSourceRun` and the key builders; only the DynamoDB client, the domain API, Bedrock and the membership read are fakes that answer as they do.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the by-id lookup reads the id as given, not lowercased), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
