---
item: 7.617.00
test: voc-datalake/lambda/stream/src/assistant/plan/plan-personas.test.ts::withPlanPersonas > the model's flag on an existing project's document is dropped before the card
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/plan-personas.test.ts -t '^withPlanPersonas > the model'"'"'s flag on an existing project'"'"'s document is dropped before the card$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The model's own all_personas is kept.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts b/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
@@ -61,7 +61,7 @@
   const created = createdProjects(plan.steps);
   const steps = plan.steps.map((step) => {
     if (step.kind !== 'write' || step.write.tool !== 'generate_document') return step;
-    const args = withoutFlag(step.write.args);
+    const args = { ...step.write.args }; // voc-eval break
     const project = canonicalJson(args.project_id ?? null);
     const wired = !namesPersonas(args) && created.has(project)
       && [...(ancestors.get(step.id) ?? [])].some((id) => waits.get(id) === project);
```

## Red

```
     × the model's flag on an existing project's document is dropped before the card 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 16 skipped (17)
 FAIL  src/assistant/plan/plan-personas.test.ts > withPlanPersonas > the model's flag on an existing project's document is dropped before the card
AssertionError: expected { project_id: 'proj_1', …(5) } to not have property "all_personas"
- Expected:
+ Received:
 ❯ src/assistant/plan/plan-personas.test.ts:84:58
```

## Green

After `plan-personas.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > the model's flag on an existing project's document is dropped before the card 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > the model's flag on an existing project's document is dropped before the card 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > the model's flag on an existing project's document is dropped before the card 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

## Reasons

- **Tests the item.** The model's flag on an existing project's document is dropped before the card.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the model's own all_personas is kept), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's follow-ups, 12-19 21:13) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
