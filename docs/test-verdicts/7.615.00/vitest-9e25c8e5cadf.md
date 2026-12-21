---
item: 7.615.00
test: voc-datalake/lambda/stream/src/plan-step/think-workspace-deleted.test.ts::a think step whose workspace is deleted while it runs > reads nothing when the status read fails, and fails as a retry may get past
digest: 939430d682d3b984dd042d60c63f4e3e90e262c93d6bf0ba8d75330b3029bc7f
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/think-workspace-deleted.test.ts -t '^a think step whose workspace is deleted while it runs > reads nothing when the status read fails, and fails as a retry may get past$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A failed status read counts the workspace live.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts b/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts
@@ -98,7 +98,7 @@
   claims: Pick<CallerClaims, 'voc:workspace'>): { workspaceLive?: () => Promise<boolean> } {
   const named = claims['voc:workspace']?.trim() ?? '';
   if (named === '' || membership === undefined) return {};
-  return { workspaceLive: () => membership.isActive(named) };
+  return { workspaceLive: () => membership.isActive(named).catch(() => true) };  // voc-eval break
 }
 
 /** Whether a run may go on to its next tool round: no check to make, or its workspace still `active`. */
```

## Red

```
     × reads nothing when the status read fails, and fails as a retry may get past 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/plan-step/think-workspace-deleted.test.ts > a think step whose workspace is deleted while it runs > reads nothing when the status read fails, and fails as a retry may get past
AssertionError: expected [ 2, 3, 2 ] to strictly equal [ +0, 1, 1 ]
- Expected
+ Received
-   0,
-   1,
-   1,
+   2,
+   3,
+   2,
 ❯ src/plan-step/think-workspace-deleted.test.ts:88:49
```

## Green

After `workspace-member.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/plan-step/think-workspace-deleted.test.ts > a think step whose workspace is deleted while it runs > reads nothing when the status read fails, and fails as a retry may get past 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/plan-step/think-workspace-deleted.test.ts > a think step whose workspace is deleted while it runs > reads nothing when the status read fails, and fails as a retry may get past 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/plan-step/think-workspace-deleted.test.ts > a think step whose workspace is deleted while it runs > reads nothing when the status read fails, and fails as a retry may get past 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Reads nothing when the status read fails, and fails as a retry may get past.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a failed status read counts the workspace live), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's a88d338a1, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
