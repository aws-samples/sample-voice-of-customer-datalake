---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/setup-reads.test.ts::the setup reads in a workspace (list_scrapers, get_scraper_status, list_review_site_methods) > each setup read reads a verified member's workspace from the chat
digest: 9b00b1f5f3e7d01390c5b413427b2c8de7f52c76f2c1cbeeae41912a34d5f6ca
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/setup-reads.test.ts -t '^the setup reads in a workspace \(list_scrapers, get_scraper_status, list_review_site_methods\) > each setup read reads a verified member'"'"'s workspace from the chat$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

list_review_site_methods answers a verified member's workspace nothing, with no call.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
@@ -296,7 +296,7 @@
   ), async (input, ctx) => {
     parseToolInput(noInput, input);
     // What a workspace learned is its own: read only through the verified scope (read-scope.ts).
-    await readWorkspaceOf(ctx);
+    if ((await readWorkspaceOf(ctx)) !== undefined) return { content: jsonResult({ count: 0 }) };
     const body = await get({
       fn: 'scrapers', path: '/scrapers/review-methods', resource: '/scrapers/{proxy+}',
       pathParameters: { proxy: 'review-methods' },
```

## Red

```
     × each setup read reads a verified member's workspace from the chat 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/assistant/tools/server/setup-reads.test.ts > the setup reads in a workspace (list_scrapers, get_scraper_status, list_review_site_methods) > each setup read reads a verified member's workspace from the chat
AssertionError: list_review_site_methods: expected 0 to be greater than 0
 ❯ src/assistant/tools/server/setup-reads.test.ts:31:39
```

The failure is the test's own expectation, shown above.

## Green

After `workspace.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > the setup reads in a workspace (list_scrapers, get_scraper_status, list_review_site_methods) > each setup read reads a verified member's workspace from the chat 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > the setup reads in a workspace (list_scrapers, get_scraper_status, list_review_site_methods) > each setup read reads a verified member's workspace from the chat 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > the setup reads in a workspace (list_scrapers, get_scraper_status, list_review_site_methods) > each setup read reads a verified member's workspace from the chat 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Each setup read reads a verified member's workspace from the chat.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (list_review_site_methods answers a verified member's workspace nothing, with no call), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
