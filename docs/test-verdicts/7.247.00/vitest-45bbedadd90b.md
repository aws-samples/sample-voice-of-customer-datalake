---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/internal-api.test.ts::createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job
digest: f6587abfe18c182125a1f1d22ba1bd0e05e7758b977ee1209c375522393b83b4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
@@ -290,7 +290,7 @@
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
      Tests  1 failed | 101 skipped (102)
 FAIL  src/assistant/tools/internal-api.test.ts > createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job
AssertionError: promise resolved "{ runs: [] }" instead of rejecting
- Expected
+ Received
- Error {
-   "message": "rejected promise",
+ {
+   "runs": [],
 ❯ src/assistant/tools/internal-api.test.ts:254:49
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/assistant/tools/internal-api.test.ts > createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

```
✓ src/assistant/tools/internal-api.test.ts > createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
```

```
✓ src/assistant/tools/internal-api.test.ts > createInternalApiInvoker > lets the manual import API be read only for its import history, never a parse job 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 101 skipped (102)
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
- **Judged again** by voc-eval2/1 on tree 045d780a at b9d92a780 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.247.00, taken for voc-eval/248 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
