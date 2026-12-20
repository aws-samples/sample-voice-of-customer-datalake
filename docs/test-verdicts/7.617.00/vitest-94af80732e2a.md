---
item: 7.617.00
test: voc-datalake/lambda/stream/src/assistant/plan/plan-personas.test.ts::withPlanPersonas > a document not after the personas' wait is unchanged (the personas are not made yet)
digest: 6d74cd5e1b0f24e0bb61eeaea5791a496f2fa48293cab789c72b158f0456ab63
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/plan-personas.test.ts -t '^withPlanPersonas > a document not after the personas'"'"' wait is unchanged \(the personas are not made yet\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A document after the personas' job, not its wait, is wired.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts b/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
@@ -31,7 +31,7 @@
   return new Map(steps.flatMap((step) => {
     const job = byId.get(waitedJobStep(step) ?? '');
     if (job?.kind !== 'write' || job.write.tool !== 'generate_personas') return [];
-    return [[step.id, canonicalJson(job.write.args.project_id ?? null)] as const];
+    return [[job.id, canonicalJson(job.write.args.project_id ?? null)] as const]; // voc-eval break
   }));
 }
```

## Red

```
     × a document not after the personas' wait is unchanged (the personas are not made yet) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 16 skipped (17)
 FAIL  src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document not after the personas' wait is unchanged (the personas are not made yet)
AssertionError: expected true to be undefined
- Expected:
+ Received:
 ❯ src/assistant/plan/plan-personas.test.ts:53:64
```

## Green

After `plan-personas.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document not after the personas' wait is unchanged (the personas are not made yet) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document not after the personas' wait is unchanged (the personas are not made yet) 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document not after the personas' wait is unchanged (the personas are not made yet) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

## Reasons

- **Tests the item.** A document not after the personas' wait is unchanged (the personas are not made yet).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a document after the personas' job, not its wait, is wired), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's O7, 12-19 14:31, with its 16:55 clone fix) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
