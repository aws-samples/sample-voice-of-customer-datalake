---
item: 7.615.00
test: voc-datalake/lambda/stream/src/plan-step/think-workspace-deleted.test.ts::a think step whose workspace is deleted while it runs > reads nothing when the workspace is deleted before its first round
digest: f1b8bed3ba40f415717bf02d81df4bd83e030cce15813ca718a468d37f2fb5b1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/think-workspace-deleted.test.ts -t '^a think step whose workspace is deleted while it runs > reads nothing when the workspace is deleted before its first round$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The think step gets no status check.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/run-step.ts b/voc-datalake/lambda/stream/src/plan-step/run-step.ts
--- a/voc-datalake/lambda/stream/src/plan-step/run-step.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/run-step.ts
@@ -92,7 +92,7 @@
     const id = await modelId();
     // And again before each of its tool rounds (7.615.00): a workspace deleted mid-step is read no further.
     const ctx = { ...readContext(claims, isAdmin, id, env, { limits, readScope }),
-      ...workspaceLiveCheck(deps.membership, claims) };
+    };  // voc-eval break
     return runThinkStep(deps, { step, ctx, context, modelId: id });
   }
   return runWriteStep(deps, { event: { ...event, step }, claims, isAdmin, env, modelId });
```

## Red

```
     × reads nothing when the workspace is deleted before its first round 13ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/plan-step/think-workspace-deleted.test.ts > a think step whose workspace is deleted while it runs > reads nothing when the workspace is deleted before its first round
AssertionError: expected [ 2, 3 ] to strictly equal [ +0, 1 ]
- Expected
+ Received
-   0,
-   1,
+   2,
+   3,
 ❯ src/plan-step/think-workspace-deleted.test.ts:75:36
```

## Green

After `run-step.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/plan-step/think-workspace-deleted.test.ts > a think step whose workspace is deleted while it runs > reads nothing when the workspace is deleted before its first round 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/plan-step/think-workspace-deleted.test.ts > a think step whose workspace is deleted while it runs > reads nothing when the workspace is deleted before its first round 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/plan-step/think-workspace-deleted.test.ts > a think step whose workspace is deleted while it runs > reads nothing when the workspace is deleted before its first round 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Reads nothing when the workspace is deleted before its first round.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the think step gets no status check), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's a88d338a1, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
