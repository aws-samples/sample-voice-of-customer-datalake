---
item: 7.233.00
test: voc-datalake/lambda/stream/src/plan-step/run-step.test.ts::think steps > search_feedback in a workspace (B slice 1): the approver's membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it
digest: bb21139a778c6cf03d6974ec147e8566226288989252f3a4dc275b32fc876da3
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/run-step.test.ts -t '^think steps > search_feedback in a workspace \(B slice 1\): the approver'"'"'s membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `schemas` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4554281b7, the carry's base.

## Break

A plan step checks the membership at its start, before any tool asks.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/run-step.ts b/voc-datalake/lambda/stream/src/plan-step/run-step.ts
--- a/voc-datalake/lambda/stream/src/plan-step/run-step.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/run-step.ts
@@ -88,6 +88,7 @@
     // Fresh, when a read tool first asks in this step: a removed member's plan reads none of the workspace's rows, and a
     // step that reads nothing makes no membership read.
     const readScope = lazyReadScope(deps.membership, claims);
+    await readScope.resolve();
     const id = await modelId();
     return runThinkStep(deps, { step, ctx: readContext(claims, isAdmin, id, env, { limits, readScope }), context, modelId: id });
   }
```

## Red

```
       × makes no membership read in a step that reads nothing, so a failing read cannot fail it 12ms
 Test Files  1 failed (1)
      Tests  1 failed | 43 skipped (44)
 FAIL  src/plan-step/run-step.test.ts > think steps > search_feedback in a workspace (B slice 1): the approver's membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it
AssertionError: expected [ 'failed', [ 'asked' ] ] to strictly equal [ 'done', [] ]
- Expected
+ Received
-   "done",
-   [],
+   "failed",
+   [
+     "asked",
+   ],
 ❯ src/plan-step/run-step.test.ts:374:38
```

The failure is the test's own expectation, shown above.

## Green

After `run-step.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/plan-step/run-step.test.ts > think steps > search_feedback in a workspace (B slice 1): the approver's membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ src/plan-step/run-step.test.ts > think steps > search_feedback in a workspace (B slice 1): the approver's membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

```
 ✓ src/plan-step/run-step.test.ts > think steps > search_feedback in a workspace (B slice 1): the approver's membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 43 skipped (44)
```

## Reasons

- **Tests the item.** Makes no membership read in a step that reads nothing, so a failing read cannot fail it.
- **Real path.** The real tools (`search_feedback`, `get_source_run`), `readWorkspaceOf` and the read scopes, the chat run (`runAssistant` over a parsed Lambda event) and the plan step (`runPlanStep`), the date scan, the by-id lookup, `readSourceRun` and the key builders; only the DynamoDB client, the domain API, Bedrock and the membership read are fakes that answer as they do.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a plan step checks the membership at its start, before any tool asks), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
