---
item: 7.233.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/workspace-reads.test.ts::get_source_run in a workspace > reads a member's workspace runs
digest: 95f54cc40dc3dfb15a8ec025c23f310e6b8dd170e1b5d7013d87f19def23ca8a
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/workspace-reads.test.ts -t '^get_source_run in a workspace > reads a member'"'"'s workspace runs$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `schemas` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4554281b7, the carry's base.

## Break

get_source_run reads the deployment's runs whatever the scope (the workspace never passed).

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/source-tools.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/source-tools.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/source-tools.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/source-tools.ts
@@ -66,7 +66,7 @@
     if (!ctx.isAdmin) throw new AssistantToolError('not_permitted', 'get_source_run is only available to administrators.');
     const args = parseToolInput(sourceRunInput, input);
     // In a workspace, a verified member's own runs; a named workspace nobody verified is refused (read-scope.ts).
-    const row = await deps.readSourceRun(args.source, args.execution_id, await readWorkspaceOf(ctx));
+    const row = await deps.readSourceRun(args.source, args.execution_id, undefined);
     if (row === undefined && args.execution_id !== undefined) {
       throw new AssistantToolError('not_found', `No run ${args.execution_id} of ${args.source}.`);
     }
```

## Red

```
     × reads a member's workspace runs 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/assistant/tools/server/workspace-reads.test.ts > get_source_run in a workspace > reads a member's workspace runs
AssertionError: expected [ [ 's3_import', undefined, …(1) ] ] to strictly equal [ [ 's3_import', undefined, …(1) ] ]
- Expected
+ Received
-     "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8",
+     undefined,
 ❯ src/assistant/tools/server/workspace-reads.test.ts:26:19
```

The failure is the test's own expectation, shown above.

## Green

After `source-tools.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/workspace-reads.test.ts > get_source_run in a workspace > reads a member's workspace runs 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/server/workspace-reads.test.ts > get_source_run in a workspace > reads a member's workspace runs 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/server/workspace-reads.test.ts > get_source_run in a workspace > reads a member's workspace runs 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Reads a member's workspace runs.
- **Real path.** The real tools (`search_feedback`, `get_source_run`), `readWorkspaceOf` and the read scopes, the chat run (`runAssistant` over a parsed Lambda event) and the plan step (`runPlanStep`), the date scan, the by-id lookup, `readSourceRun` and the key builders; only the DynamoDB client, the domain API, Bedrock and the membership read are fakes that answer as they do.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (get_source_run reads the deployment's runs whatever the scope (the workspace never passed)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
