---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/internal-api.test.ts::createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job
digest: 7da614d7236f17364b5b752294fb13473a948dbb449724a09970c7eb6a06bf74
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/internal-api.test.ts -t '^createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

The manual import API may be read on any path, a parse job too.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
@@ -259,7 +259,7 @@
 };
 
 function assertAllowed(call: ApiCall): void {
-  if (call.method === 'GET' && (GET_PATHS[call.fn]?.(call.path) ?? true)) return;
+  if (call.method === 'GET') return;
   if (call.method === 'POST' && READ_POSTS.get(call.resource) === call.fn
     && pathMatchesResource(call.path, call.resource)) return;
   throw new AssistantToolError('not_permitted', 'The assistant can only read data; that request is not allowed.');
```

## Red

```
     × lets the manual import API be read only for its import history, never a parse job 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 76 skipped (77)
 FAIL  src/assistant/tools/internal-api.test.ts > createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job
AssertionError: promise resolved "{ runs: [] }" instead of rejecting
- Expected
+ Received
- Error {
-   "message": "rejected promise",
+ {
+   "runs": [],
 ❯ src/assistant/tools/internal-api.test.ts:207:49
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/assistant/tools/internal-api.test.ts > createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 76 skipped (77)
```

```
✓ src/assistant/tools/internal-api.test.ts > createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 76 skipped (77)
```

```
✓ src/assistant/tools/internal-api.test.ts > createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 76 skipped (77)
```

## Reasons

- **Tests the item.** Lets the manual import API be read only for its import history, never a parse job.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the manual import API may be read on any path, a parse job too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e, run on its staged tree b3d007bc): a later carry edited this test's file or its chain, which moved its digest. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
