---
item: 7.617.00
test: voc-datalake/lambda/stream/src/assistant/plan/plan-personas.test.ts::withPlanPersonas > the model's flag on an existing project's document is dropped before the card
digest: cc3a069dd0efc73fb50d9fab7e4cad258e7694346cec754198e3f9f29eb12c1c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
@@ -58,7 +58,7 @@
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
     × the model's flag on an existing project's document is dropped before the card 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 14 skipped (15)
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
      Tests  1 passed | 14 skipped (15)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > the model's flag on an existing project's document is dropped before the card 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 14 skipped (15)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > the model's flag on an existing project's document is dropped before the card 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 14 skipped (15)
```

## Reasons

- **Tests the item.** The model's flag on an existing project's document is dropped before the card.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the model's own all_personas is kept), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's follow-ups, 12-19 21:13) at 243444ff4 with 7.617.00's tree.
