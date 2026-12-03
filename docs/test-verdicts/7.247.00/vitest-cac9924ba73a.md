---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/registry.test.ts::selectToolset > offers the chat what is set up and what is running, and no setup write (the owner, 2026-12-02)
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/registry.test.ts -t '^selectToolset > offers the chat what is set up and what is running, and no setup write \(the owner, 2026-12-02\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

The chat is offered no setup reads outside the scrapers pack.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/registry.ts b/voc-datalake/lambda/stream/src/assistant/tools/registry.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/registry.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/registry.ts
@@ -34,7 +34,7 @@
   const extra = new Set(options.alsoInclude);
   const tools = catalogue.filter((tool) => {
     if (!options.isAdmin && isAdminOnly(tool)) return false;
-    if (extra.has(tool.name) || (tool.kind === 'server' && pageReads.includes(tool.name))) return true;
+    if (extra.has(tool.name)) return true;
     if (tool.name === 'web_search' && !options.webSearch) return false;
     return packs.includes(tool.pack);
   });
```

## Red

```
     × offers the chat what is set up and what is running, and no setup write (the owner, 2026-12-02) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 44 skipped (45)
 FAIL  src/assistant/tools/registry.test.ts > selectToolset > offers the chat what is set up and what is running, and no setup write (the owner, 2026-12-02)
AssertionError: expected [] to strictly equal [ 'list_scrapers', …(1) ]
- Expected
+ Received
- [
-   "list_scrapers",
-   "get_scraper_status",
- ]
+ []
 ❯ src/assistant/tools/registry.test.ts:96:10
```

The failure is the test's own expectation, shown above.

## Green

After `registry.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/registry.test.ts > selectToolset > offers the chat what is set up and what is running, and no setup write (the owner, 2026-12-02) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 44 skipped (45)
```

```
 ✓ src/assistant/tools/registry.test.ts > selectToolset > offers the chat what is set up and what is running, and no setup write (the owner, 2026-12-02) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 44 skipped (45)
```

```
 ✓ src/assistant/tools/registry.test.ts > selectToolset > offers the chat what is set up and what is running, and no setup write (the owner, 2026-12-02) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 44 skipped (45)
```

## Reasons

- **Tests the item.** Offers the chat what is set up and what is running, and no setup write (the owner, 2026-12-02).
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the chat is offered no setup reads outside the scrapers pack), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
