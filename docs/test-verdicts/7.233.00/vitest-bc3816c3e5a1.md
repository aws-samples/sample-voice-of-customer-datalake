---
item: 7.233.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/workspace-reads.test.ts::get_source_run in a workspace > refuses a named workspace that was not verified (an admin who is not a member too) and reads nothing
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/workspace-reads.test.ts -t '^get_source_run in a workspace > refuses a named workspace that was not verified \(an admin who is not a member too\) and reads nothing$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `schemas` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4554281b7, the carry's base.

## Break

A refused scope reads the deployment's rows instead of refusing.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/read-scope.ts b/voc-datalake/lambda/stream/src/assistant/tools/read-scope.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/read-scope.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/read-scope.ts
@@ -79,6 +79,5 @@
   readonly claims: CallerClaims; readonly readScope?: ReadScope | LazyReadScope;
 }): Promise<string | undefined> {
   const scope = await scopeOf(ctx);
-  if (scope.kind === 'refused') throw new AssistantToolError('not_permitted', NOT_A_MEMBER_TO_READ);
   return scope.kind === 'workspace' ? scope.workspace : undefined;
 }
```

## Red

```
     × refuses a named workspace that was not verified (an admin who is not a member too) and reads nothing 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/assistant/tools/server/workspace-reads.test.ts > get_source_run in a workspace > refuses a named workspace that was not verified (an admin who is not a member too) and reads nothing
AssertionError: promise resolved "{ content: '{"source":"s3_import","s…' }" instead of rejecting
- Expected
+ Received
- Error {
-   "message": "rejected promise",
+ {
+   "content": "{\"source\":\"s3_import\",\"status\":\"never_run\"}",
 ❯ src/assistant/tools/server/workspace-reads.test.ts:32:61
```

The failure is the test's own expectation, shown above.

## Green

After `read-scope.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/workspace-reads.test.ts > get_source_run in a workspace > refuses a named workspace that was not verified (an admin who is not a member too) and reads nothing 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/server/workspace-reads.test.ts > get_source_run in a workspace > refuses a named workspace that was not verified (an admin who is not a member too) and reads nothing 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/server/workspace-reads.test.ts > get_source_run in a workspace > refuses a named workspace that was not verified (an admin who is not a member too) and reads nothing 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Refuses a named workspace that was not verified (an admin who is not a member too) and reads nothing.
- **Real path.** The real tools (`search_feedback`, `get_source_run`), `readWorkspaceOf` and the read scopes, the chat run (`runAssistant` over a parsed Lambda event) and the plan step (`runPlanStep`), the date scan, the by-id lookup, `readSourceRun` and the key builders; only the DynamoDB client, the domain API, Bedrock and the membership read are fakes that answer as they do.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a refused scope reads the deployment's rows instead of refusing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
