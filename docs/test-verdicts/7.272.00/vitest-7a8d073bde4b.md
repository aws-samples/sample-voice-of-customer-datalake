---
item: 7.272.00
test: voc-datalake/lambda/stream/src/assistant/tools/guidance-failed-lookup.test.ts::a plan_lookup that errors > tells a workspace's refusal from a lookup that errors: what cannot happen there, in its words
digest: 817aa96c3b4ec646f778cc34e21d5820911ac3b5f545f903e5db34453ea9a533
verdict: ACCEPT
evaluator: voc-eval/187
author: voc-mp-e/author
sha: f1af504ab
tree: 4ae161e0a77cc96d290e0cc6abaebb783a108cf8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace that still shares the deployment's data (read from the server once per run, fail closed), a plan step or a direct write that lands in the deployment's shared rows (a project's, an automation's or a flow's create, a participant list and its people) is refused before its card in the server's sentence, and an agent's run, enable or cancel in any workspace; propose_plan names every refused step in step order; the catalogue lists web_search only while web search is on; the guidance says to quote a failed lookup and still propose the plan, and to name every failing condition of the agent route.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/guidance-failed-lookup.test.ts -t '^a plan_lookup that errors > tells a workspace'"'"'s refusal from a lookup that errors: what cannot happen there, in its words$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f1af504ab, the carry's base.

## Break

The failed-lookup line does not tell a workspace's refusal from a failed lookup.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
@@ -63,9 +63,7 @@
     + 'assumes instead (e.g. "list_scrapers failed: \u2026, so I assume no scraper for it exists yet"), put the assumption in '
     + 'the title of the step it shapes, which the plan card shows (e.g. "Add the iOS app (assumed not connected yet)"), and '
     + 'still propose the whole plan in the same answer. Ask instead only when the plan cannot be written without the '
-    + 'fact, such as an id the user did not give and no lookup returned (never guess one). A refusal that names the '
-    + 'workspace (its data shared across the deployment, or no agent run there) is not a failed lookup: say what cannot '
-    + 'happen there, in its words.',
+    + 'fact, such as an id the user did not give and no lookup returned (never guess one).',
   '- Import, analyse and build in ONE plan, one approval (e.g. "import <company>\u2019s reviews, find the top issue and make '
     + 'a project with personas, a PR/FAQ and a prototype for it"): a create_app_connector step for each app or review page, '
     + 'producing source_platform; then for each kind of source (app_reviews_ios, app_reviews_android, web_reviews) ONE '
```

## Red

```
     × tells a workspace's refusal from a lookup that errors: what cannot happen there, in its words 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/assistant/tools/guidance-failed-lookup.test.ts > a plan_lookup that errors > tells a workspace's refusal from a lookup that errors: what cannot happen there, in its words
AssertionError: expected '- A plan_lookup that fails (an error …' to contain 'A refusal that names the workspace (i…'
Expected: "A refusal that names the workspace (its data shared across the deployment, or no agent run there) is not a failed lookup: say what cannot happen there, in its words."
Received: "- A plan_lookup that fails (an error or a refusal) is no reason to stop: quote its error to the user, say what the plan assumes instead (e.g. "list_scrapers failed: …, so I assume no scraper for it exists yet"), put the assumption in the title of the step it shapes, which the plan card shows (e.g. "Add the iOS app (assumed not connected yet)"), and still propose the whole plan in the same answer. Ask instead only when the plan cannot be written without the fact, such as an id the user did not give and no lookup returned (never guess one)."
 ❯ src/assistant/tools/guidance-failed-lookup.test.ts:33:20
```

The failure is the test's own expectation, shown above.

## Green

After `guidance.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/guidance-failed-lookup.test.ts > a plan_lookup that errors > tells a workspace's refusal from a lookup that errors: what cannot happen there, in its words 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/tools/guidance-failed-lookup.test.ts > a plan_lookup that errors > tells a workspace's refusal from a lookup that errors: what cannot happen there, in its words 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/tools/guidance-failed-lookup.test.ts > a plan_lookup that errors > tells a workspace's refusal from a lookup that errors: what cannot happen there, in its words 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Tells a workspace's refusal from a lookup that errors: what cannot happen there, in its words.
- **Real path.** The real chat runtime (`runtime/run.ts` with its tool-call loop), the workspace rules (`plan/workspace-plan-rules.ts`), propose_plan, plan_catalogue and the tool guidance, over the suite's fake model, toolset and session store; the sharing read given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the failed-lookup line does not tell a workspace's refusal from a failed lookup), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
