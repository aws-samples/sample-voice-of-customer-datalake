---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/guidance.mutation.test.ts::buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then
digest: f3779223ef0fcd72cc3f0ccfbdb3797828d09295463e11b28b2eea7a9b1ae040
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

On the chat page the assistant can see what is set up and what is running: list_scrapers, get_scraper_status, list_review_site_methods, and for administrators get_source_run, list_source_runs and list_import_runs, each read in the caller's verified workspace scope and refused before any call for a scope that was not verified; no setup write; one guidance line naming only the reads the caller has; think steps never offered list_import_runs; the manual import API read only for its history; the recall sends the caller's workspace.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/guidance.mutation.test.ts -t '^buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

The setup reads line is given on the scrapers page too.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
@@ -355,7 +355,7 @@
   // Only with the write it ends in: a view-only caller (project writes dropped) is never interviewed.
   if (names.has('update_product_context')) sections.push(PRODUCT_INTERVIEW_GUIDANCE);
   // The setup reads (the chat's PAGE_READ_TOOLS, or a thread tail's) on a page without the scrapers pack's guidance.
-  if (names.has('list_scrapers') && !packs.includes('scrapers')) sections.push(setupReadsGuidance(names));
+  if (names.has('list_scrapers')) sections.push(setupReadsGuidance(names));
   if (names.has('web_search')) {
     sections.push('- Public web search is on for this conversation: web_search, and cite every web source inline.');
   }
```

## Red

```
     × adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then
AssertionError: expected [ '## Tools', …(34) ] to not include '- What is set up and running: list_sc…'
 ❯ src/assistant/tools/guidance.mutation.test.ts:126:60
```

## Green

After `guidance.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the setup reads line is given on the scrapers page too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
