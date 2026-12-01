---
item: 7.212.00
test: voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx::Knowledge review: Reject > rejects the draft with the reason, sending nothing else
digest: c653927a47d49703e82a9f648e63b90a028e5d49a45d6471eb08f346a631f25c
verdict: ACCEPT
evaluator: voc-eval/113
author: voc-mp-b/author
sha: 560b1667f
tree: bf2cfac68a91825b81f8aa8fc9428b2e2ae67161
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

On the knowledge review an approver rejects a draft beside Approve, with a reason: Reject asks why before it sends anything, sends `{reason}` alone, says it is rejected, Cancel goes back with focus on its button, and a 409 says the version moved. A rejected version shows Rejected with who, when and why, and offers no Approve or Reject.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx -t '^Knowledge review: Reject > rejects the draft with the reason, sending nothing else$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 560b1667f, the carry's base.

## Break

The client sends the version beside the reason (`{reason, version}`).

```diff
diff --git a/voc-datalake/frontend/src/api/engineeringKnowledgeApi.ts b/voc-datalake/frontend/src/api/engineeringKnowledgeApi.ts
--- a/voc-datalake/frontend/src/api/engineeringKnowledgeApi.ts
+++ b/voc-datalake/frontend/src/api/engineeringKnowledgeApi.ts
@@ -264,7 +264,7 @@
     return strictly(PackVersionSchema, isRecord(answer) ? answer.version : undefined, 'approval')
   },
   rejectPack: async (connection: string, segment: string, version: number, reason: string): Promise<PackVersion> => {
-    const answer = await fetchApi<unknown>(rejectPath(connection, segment, version), post({ reason }))
+    const answer = await fetchApi<unknown>(rejectPath(connection, segment, version), post({ reason, version }))
     return strictly(PackVersionSchema, isRecord(answer) ? answer.version : undefined, 'rejection')
   },
   tenets: async (connection: string): Promise<TenetsOverview> =>
```

## Red

```
     × rejects the draft with the reason, sending nothing else 5255ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: Reject > rejects the draft with the reason, sending nothing else
AssertionError: expected { …(2) } to strictly equal { Object (reason) }
- Expected
+ Received
+   "version": 2,
 ❯ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx:52:95
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The sent body is not `{reason}` alone, at the test's `toStrictEqual`.

## Green

After `engineeringKnowledgeApi.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: Reject > rejects the draft with the reason, sending nothing else 249ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: Reject > rejects the draft with the reason, sending nothing else 251ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: Reject > rejects the draft with the reason, sending nothing else 253ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Reject sends the draft's rejection with the reason and nothing else, and says it is rejected.
- **Real path.** The real `KnowledgeReview` and its API client, rendered with the shared knowledge-review render, over a routed fetch double (the API's edge) that records what was sent.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the version sent too, the body is not {reason}.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
