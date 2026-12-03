---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/registry.test.ts::selectToolset > keeps a page read tool a read: none is a write, and each keeps its own pack
digest: b716f1596a34a34bfb285d4af96a59c16d7e0c21c4072988a2367186c1eef6e9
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/registry.test.ts -t '^selectToolset > keeps a page read tool a read: none is a write, and each keeps its own pack$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

The chat page's reads take a write (create_scraper).

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/contract.ts b/voc-datalake/lambda/stream/src/assistant/contract.ts
--- a/voc-datalake/lambda/stream/src/assistant/contract.ts
+++ b/voc-datalake/lambda/stream/src/assistant/contract.ts
@@ -100,7 +100,7 @@
  * admin gate.
  */
 export const PAGE_READ_TOOLS: Partial<Record<PageKind, readonly ServerToolName[]>> = {
-  chat: ['list_scrapers', 'get_scraper_status', 'get_source_run', 'list_source_runs', 'list_import_runs'],
+  chat: ['list_scrapers', 'get_scraper_status', 'get_source_run', 'list_source_runs', 'list_import_runs', 'create_scraper'],
 };
 
 /** Packs whose tools are only offered to callers in the `admins` group. */
```

## Red

```
     × keeps a page read tool a read: none is a write, and each keeps its own pack 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 44 skipped (45)
 FAIL  src/assistant/tools/registry.test.ts > selectToolset > keeps a page read tool a read: none is a write, and each keeps its own pack
AssertionError: expected { …(9) } to match object { kind: 'server', pack: undefined }
- Expected
+ Received
-   "kind": "server",
-   "pack": undefined,
+   "kind": "client",
+   "pack": "scrapers",
 ❯ src/assistant/tools/registry.test.ts:105:60
```

The failure is the test's own expectation, shown above.

## Green

After `contract.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/registry.test.ts > selectToolset > keeps a page read tool a read: none is a write, and each keeps its own pack 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 44 skipped (45)
```

```
 ✓ src/assistant/tools/registry.test.ts > selectToolset > keeps a page read tool a read: none is a write, and each keeps its own pack 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 44 skipped (45)
```

```
 ✓ src/assistant/tools/registry.test.ts > selectToolset > keeps a page read tool a read: none is a write, and each keeps its own pack 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 44 skipped (45)
```

## Reasons

- **Tests the item.** Keeps a page read tool a read: none is a write, and each keeps its own pack.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the chat page's reads take a write (create_scraper)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
