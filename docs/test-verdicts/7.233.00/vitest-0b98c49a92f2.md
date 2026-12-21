---
item: 7.233.00
test: voc-datalake/lambda/stream/src/plan-step/run-step.test.ts::think steps > search_feedback in a workspace (B slice 1): the approver's membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it
digest: aef8dd54cfaf36639afde62c8c06bfaecd20d4a4f068044a2bb73151eea73a97
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to 7.236.00's carry's staged tree (the `tree` above): re-recorded there, its digest having moved with slice 3's edits to the file. The author's tree was not edited. Recorded at 71a653659, that carry's base.

## Break

A plan step checks the membership at its start, before any tool asks.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/run-step.ts b/voc-datalake/lambda/stream/src/plan-step/run-step.ts
--- a/voc-datalake/lambda/stream/src/plan-step/run-step.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/run-step.ts
@@ -98,6 +98,7 @@
     // Fresh, when a read tool first asks in this step: a removed member's plan reads none of the workspace's rows, and a
     // step that reads nothing makes no membership read.
     const readScope = lazyReadScope(deps.membership, claims);
+    await readScope.resolve();
     const id = await modelId();
     // And again before each of its tool rounds (7.615.00): a workspace deleted mid-step is read no further.
     const ctx = { ...readContext(claims, isAdmin, id, env, { limits, readScope }),
```

## Red

```
       × makes no membership read in a step that reads nothing, so a failing read cannot fail it 13ms
 Test Files  1 failed (1)
      Tests  1 failed | 53 skipped (54)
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
 ❯ src/plan-step/run-step.test.ts:429:38
```

## Green

After `run-step.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/plan-step/run-step.test.ts > think steps > search_feedback in a workspace (B slice 1): the approver's membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 53 skipped (54)
```

```
 ✓ src/plan-step/run-step.test.ts > think steps > search_feedback in a workspace (B slice 1): the approver's membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 53 skipped (54)
```

```
 ✓ src/plan-step/run-step.test.ts > think steps > search_feedback in a workspace (B slice 1): the approver's membership, checked when a tool first asks > makes no membership read in a step that reads nothing, so a failing read cannot fail it 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 53 skipped (54)
```

## Reasons

- **Tests the item.** Makes no membership read in a step that reads nothing, so a failing read cannot fail it.
- **Real path.** The real tools (`search_feedback`, `get_source_run`), `readWorkspaceOf` and the read scopes, the chat run (`runAssistant` over a parsed Lambda event) and the plan step (`runPlanStep`), the date scan, the by-id lookup, `readSourceRun` and the key builders; only the DynamoDB client, the domain API, Bedrock and the membership read are fakes that answer as they do.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a plan step checks the membership at its start, before any tool asks), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
