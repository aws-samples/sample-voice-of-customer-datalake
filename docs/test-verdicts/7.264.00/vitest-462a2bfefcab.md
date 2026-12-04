---
item: 7.264.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan-args.test.ts::plan_catalogue names each tool’s arguments > tells plan_lookup’s caller that the listed names are what args takes
digest: c30057054394702e4ef8b827ce96a63d715c39a79c685a7825cca6ca8a5aeffb
verdict: ACCEPT
evaluator: voc-eval/183
author: voc-mp-c/author
sha: 73ae01869
tree: c121c738d71adff4bf9911e2b5a8ff0c27d475a7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The plan catalogue names each tool's arguments ("?" an optional one, `{}` when it takes none, written since 7.269.00 inside the call that reaches the tool), and plan_lookup says its args are those names; errors_quoted leaves out an argument-name error the same lookup answered on its next call, and still asks for a service error, a refused value, or an error only another tool or an earlier call answered to be quoted.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan-args.test.ts -t '^plan_catalogue names each tool’s arguments > tells plan_lookup’s caller that the listed names are what args takes$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 73ae01869, the carry's base.

## Break

plan_lookup does not say its args are the names its catalogue line lists.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
@@ -181,8 +181,7 @@
   return serverTool('plan_lookup', 'core', toolSpec(
     'plan_lookup',
     'Run one READ tool of any page (from plan_catalogue) to resolve a fact a plan needs before approval, e.g. '
-      + 'list_scrapers, get_project, find_app_store_app. `args` are that tool\u2019s own arguments: the names its '
-      + 'plan_catalogue line lists after "args:" ("?" marks an optional one). Never writes.',
+      + 'list_scrapers, get_project, find_app_store_app. `args` are that tool\u2019s own arguments. Never writes.',
     {
       tool: { type: 'string', maxLength: 64, description: 'A read tool name from plan_catalogue.' },
       args: { type: 'object', description: 'That tool\u2019s arguments.' },
```

## Red

```
     × tells plan_lookup’s caller that the listed names are what args takes 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/assistant/tools/server/plan-args.test.ts > plan_catalogue names each tool’s arguments > tells plan_lookup’s caller that the listed names are what args takes
AssertionError: expected 'Run one READ tool of any page (from p…' to contain 'the names its plan_catalogue line lis…'
Expected: "the names its plan_catalogue line lists after "args:""
Received: "Run one READ tool of any page (from plan_catalogue) to resolve a fact a plan needs before approval, e.g. list_scrapers, get_project, find_app_store_app. `args` are that tool’s own arguments. Never writes."
 ❯ src/assistant/tools/server/plan-args.test.ts:29:31
```

The failure is the test's own expectation, shown above.

## Green

After `plan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan-args.test.ts > plan_catalogue names each tool’s arguments > tells plan_lookup’s caller that the listed names are what args takes 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/tools/server/plan-args.test.ts > plan_catalogue names each tool’s arguments > tells plan_lookup’s caller that the listed names are what args takes 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/tools/server/plan-args.test.ts > plan_catalogue names each tool’s arguments > tells plan_lookup’s caller that the listed names are what args takes 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Tells plan_lookup’s caller that the listed names are what args takes.
- **Real path.** The real plan catalogue and lookup (`tools/server/plan.ts`), the eval rubric, case loader and account over the tests' own transcripts and cases; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (plan_lookup does not say its args are the names its catalogue line lists), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
