---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/deps.mutation.test.ts::getDefaultToolDeps > reads source runs from the configured aggregates table with the document client
digest: aeee6370e285447de8f1df685b2332d547c469a25601db1499a22d92a70f4630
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/deps.mutation.test.ts -t '^getDefaultToolDeps > reads source runs from the configured aggregates table with the document client$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

The default deps read a source's recent runs with no workspace.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/deps.ts b/voc-datalake/lambda/stream/src/assistant/tools/deps.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/deps.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/deps.ts
@@ -75,7 +75,7 @@
     searchAppStore: (term, country) => searchAppStore(term, country),
     lookupStoreApp,
     readSourceRun: (source, executionId, workspace) => readSourceRun(docClient, aggregatesTable, source, executionId, workspace),
-    readRecentSourceRuns: (source, limit, workspace) => readRecentSourceRuns(docClient, aggregatesTable, source, limit, workspace),
+    readRecentSourceRuns: (source, limit, workspace) => readRecentSourceRuns(docClient, aggregatesTable, source, limit),
     nowMs: () => Date.now(),
     sleep: (ms) => new Promise((resolve) => {
       setTimeout(resolve, ms);
```

## Red

```
     × reads source runs from the configured aggregates table with the document client 82ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/assistant/tools/deps.mutation.test.ts > getDefaultToolDeps > reads source runs from the configured aggregates table with the document client
AssertionError: expected [ [ [ …(5) ] ], [ [ …(4) ] ] ] to strictly equal [ [ [ …(5) ] ], [ [ …(5) ] ] ]
- Expected
+ Received
-       "ws_1",
 ❯ src/assistant/tools/deps.mutation.test.ts:104:60
```

The failure is the test's own expectation, shown above.

## Green

After `deps.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/deps.mutation.test.ts > getDefaultToolDeps > reads source runs from the configured aggregates table with the document client 60ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/deps.mutation.test.ts > getDefaultToolDeps > reads source runs from the configured aggregates table with the document client 71ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/tools/deps.mutation.test.ts > getDefaultToolDeps > reads source runs from the configured aggregates table with the document client 55ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Reads source runs from the configured aggregates table with the document client.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the default deps read a source's recent runs with no workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
