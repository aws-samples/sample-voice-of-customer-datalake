---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/guidance.mutation.test.ts::buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then
digest: a8da12fb65dab87fdf4dfb0bc924e7d0eb1e7be6279803e606ae8b3f782fc58e
verdict: ACCEPT
evaluator: voc-eval/158
author: voc-mp-c/author
sha: 3d986600e
tree: 5f8172c29d731e59ce9ba6abb29ef51fadebd4b4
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
@@ -279,7 +279,7 @@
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
     × adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then 27ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then
AssertionError: expected [ '## Tools', …(30) ] to not include '- What is set up and running: list_sc…'
 ❯ src/assistant/tools/guidance.mutation.test.ts:122:60
```

The failure is the test's own expectation, shown above.

## Green

After `guidance.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > adds the setup reads line when list_scrapers is offered without the scrapers pack, and only then 6ms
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
