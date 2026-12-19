---
item: 7.617.00
test: voc-datalake/lambda/stream/src/assistant/plan/plan-personas.test.ts::withPlanPersonas > a document of another project the plan creates is not written for these personas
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/plan-personas.test.ts -t '^withPlanPersonas > a document of another project the plan creates is not written for these personas$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A document of any project the plan creates is wired after these personas.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts b/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
@@ -61,7 +61,7 @@
     const args = withoutFlag(step.write.args);
     const project = canonicalJson(args.project_id ?? null);
     const wired = !namesPersonas(args) && created.has(project)
-      && [...(ancestors.get(step.id) ?? [])].some((id) => waits.get(id) === project);
+      && [...(ancestors.get(step.id) ?? [])].some((id) => waits.has(id)); // voc-eval break
     const next = wired ? { ...args, all_personas: true } : args;
     if (canonicalJson(next) === canonicalJson(step.write.args)) return step;
     return { ...step, write: { ...step.write, args: next } };
```

## Red

```
     × a document of another project the plan creates is not written for these personas 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 14 skipped (15)
 FAIL  src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document of another project the plan creates is not written for these personas
AssertionError: expected true to be undefined
- Expected:
+ Received:
 ❯ src/assistant/plan/plan-personas.test.ts:120:64
```

## Green

After `plan-personas.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document of another project the plan creates is not written for these personas 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 14 skipped (15)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document of another project the plan creates is not written for these personas 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 14 skipped (15)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document of another project the plan creates is not written for these personas 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 14 skipped (15)
```

## Reasons

- **Tests the item.** A document of another project the plan creates is not written for these personas.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a document of any project the plan creates is wired after these personas), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's O7, 12-19 14:31, with its 16:55 clone fix) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 at 243444ff4 with 7.617.00's tree: voc-mp-d's follow-ups (12-19 21:13) rewrote the code this record's break was in, so the same rule is broken where the code now stands.
