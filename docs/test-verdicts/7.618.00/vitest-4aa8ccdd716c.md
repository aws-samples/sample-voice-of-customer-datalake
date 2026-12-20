---
item: 7.618.00
test: voc-datalake/lambda/stream/src/assistant/plan/plan-personas.test.ts::a direct generate_document call > drops the model's all_personas before its card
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



## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/plan-personas.test.ts -t '^a direct generate_document call > drops the model'"'"'s all_personas before its card$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A direct generate_document call keeps the model's all_personas.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/client/project.ts b/voc-datalake/lambda/stream/src/assistant/tools/client/project.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/client/project.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/client/project.ts
@@ -237,7 +237,6 @@
   }).strict(),
   summarize: (args) => `Generate a ${args.doc_type === 'prd' ? 'PRD' : 'PR/FAQ'} ${q(args.title)} in project ${args.project_id}.`,
   // `all_personas` is propose_plan's alone (plan/plan-personas.ts): a direct call's is dropped before its card.
-  direct: withoutFlag,
 });
 
 const generatePersonas = defineClientTool({
```

## Red

```
     × drops the model's all_personas before its card 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 16 skipped (17)
 FAIL  src/assistant/plan/plan-personas.test.ts > a direct generate_document call > drops the model's all_personas before its card
AssertionError: expected { project_id: 'p1', …(5) } to strictly equal { project_id: 'p1', …(4) }
- Expected
+ Received
+   "all_personas": true,
 ❯ src/assistant/plan/plan-personas.test.ts:138:64
```

## Green

After `project.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/plan/plan-personas.test.ts > a direct generate_document call > drops the model's all_personas before its card 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > a direct generate_document call > drops the model's all_personas before its card 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > a direct generate_document call > drops the model's all_personas before its card 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

## Reasons

- **Tests the item.** Drops the model's all_personas before its card.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a direct generate_document call keeps the model's all_personas), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
