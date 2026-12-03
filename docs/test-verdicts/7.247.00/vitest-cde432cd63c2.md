---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/setup-reads.test.ts::list_import_runs (the recent import runs, administrators) > refuses a non-administrator and a scope that was not verified, before any call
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/setup-reads.test.ts -t '^list_import_runs \(the recent import runs, administrators\) > refuses a non-administrator and a scope that was not verified, before any call$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

list_import_runs answers a non-administrator.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
@@ -336,7 +336,6 @@
     { limit: { type: 'integer', minimum: 1, maximum: MAX_IMPORT_RUNS, description: 'How many (default 10).' } },
   ), async (input, ctx) => {
     const { limit } = parseToolInput(importRunsInput, input);
-    if (!ctx.isAdmin) throw new AssistantToolError('not_permitted', 'list_import_runs is only available to administrators.');
     // A workspace's runs only for its verified member (read-scope.ts), refused before the call otherwise.
     await readWorkspaceOf(ctx);
     const body = await get({
```

## Red

```
     × refuses a non-administrator and a scope that was not verified, before any call 30ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/assistant/tools/server/setup-reads.test.ts > list_import_runs (the recent import runs, administrators) > refuses a non-administrator and a scope that was not verified, before any call
AssertionError: promise resolved "{ content: '{"count":1,"runs":[{"run…' }" instead of rejecting
- Expected
+ Received
- Error {
-   "message": "rejected promise",
+ {
+   "content": "{\"count\":1,\"runs\":[{\"run_id\":\"0b6c7d4e-1f2a-4b3c-8d9e-0f1a2b3c4d5e\",\"method\":\"csv\",\"source\":\"csv_upload\",\"source_id\":\"lumen_csv\",\"started_at\":\"2026-12-02T20:00:00Z\",\"status\":\"running\",\"counts\":{\"received\":10,\"imported\":4,\"skipped\":0,\"duplicate\":1,\"failed\":0},\"warning_count\":0,\"error_count\":0}]}",
 ❯ src/assistant/tools/server/setup-reads.test.ts:79:131
```

The failure is the test's own expectation, shown above.

## Green

After `workspace.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > list_import_runs (the recent import runs, administrators) > refuses a non-administrator and a scope that was not verified, before any call 15ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > list_import_runs (the recent import runs, administrators) > refuses a non-administrator and a scope that was not verified, before any call 38ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > list_import_runs (the recent import runs, administrators) > refuses a non-administrator and a scope that was not verified, before any call 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Refuses a non-administrator and a scope that was not verified, before any call.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (list_import_runs answers a non-administrator), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
