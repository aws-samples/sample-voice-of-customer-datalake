---
item: 7.616.00
test: voc-datalake/lambda/stream/src/assistant/tools/client/propose-plan-reviews.test.ts::a plan whose personas and PR/FAQ have no import before them (P3-1) > refuses nothing when the read fails or its count is partial: the routes still refuse it
digest: 1c8b729f5536549235ac7a37a7d2c2b27953c058bc707f4196bb1e093a97350b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/client/propose-plan-reviews.test.ts -t '^a plan whose personas and PR\/FAQ have no import before them \(P3-1\) > refuses nothing when the read fails or its count is partial: the routes still refuse it$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A failed read refuses the plan.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/client/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/client/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/client/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/client/plan.ts
@@ -67,7 +67,7 @@
     return holds === false ? errorText(noReviewsErrors(steps)) : undefined;
   } catch {
     console.warn('propose_plan: the reviews check could not read the sources; the plan goes on');
-    return undefined;
+    return errorText(noReviewsErrors(steps)); // voc-eval break
   }
 }
```

## Red

```
     × refuses nothing when the read fails or its count is partial: the routes still refuse it 16ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
 FAIL  src/assistant/tools/client/propose-plan-reviews.test.ts > a plan whose personas and PR/FAQ have no import before them (P3-1) > refuses nothing when the read fails or its count is partial: the routes still refuse it
AssertionError: expected [ …(3) ] to strictly equal [ undefined, 1, undefined ]
- Expected
+ Received
-   undefined,
+   "the plan is not valid — fix every error and propose it again: [{\"step\":\"s2\",\"field\":\"write.tool\",\"message\":\"this workspace has no reviews imported in the last 30 days, which this step reads, so it would fail: put the import before it (a create_app_connector step for each app or revie
 ❯ src/assistant/tools/client/propose-plan-reviews.test.ts:52:68
```

## Green

After `plan.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/tools/client/propose-plan-reviews.test.ts > a plan whose personas and PR/FAQ have no import before them (P3-1) > refuses nothing when the read fails or its count is partial: the routes still refuse it 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/tools/client/propose-plan-reviews.test.ts > a plan whose personas and PR/FAQ have no import before them (P3-1) > refuses nothing when the read fails or its count is partial: the routes still refuse it 12ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/assistant/tools/client/propose-plan-reviews.test.ts > a plan whose personas and PR/FAQ have no import before them (P3-1) > refuses nothing when the read fails or its count is partial: the routes still refuse it 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** Refuses nothing when the read fails or its count is partial: the routes still refuse it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a failed read refuses the plan), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
