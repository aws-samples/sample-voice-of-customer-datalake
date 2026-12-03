---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/runtime/memory-recall.test.ts::recall carries the caller's workspace (the real invoker) > sends X-Workspace-Id with the recall in a workspace
digest: db2ae0b6246cad8d2bc6a15d2155b994cc3f320e0e4afaa8f0ccec1eec9840b0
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/memory-recall.test.ts -t '^recall carries the caller'"'"'s workspace \(the real invoker\) > sends X-Workspace-Id with the recall in a workspace$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

A domain call (the recall's too) never sends the caller's workspace.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/internal-api.ts
@@ -189,7 +189,7 @@
  * Accept-Encoding (this module decodes plain JSON).
  */
 function proxyHeaders(call: ApiCall, claims: CallerClaims): Record<string, string> {
-  const workspace = deploymentScoped(call) ? undefined : claims['voc:workspace'];
+  const workspace = undefined;
   return {
     'Content-Type': 'application/json',
     ...(typeof workspace === 'string' ? { 'X-Workspace-Id': workspace } : {}),
```

## Red

```
     × sends X-Workspace-Id with the recall in a workspace 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 12 skipped (13)
 FAIL  src/assistant/runtime/memory-recall.test.ts > recall carries the caller's workspace (the real invoker) > sends X-Workspace-Id with the recall in a workspace
AssertionError: expected { 'Content-Type': 'application/json' } to match object { Object (X-Workspace-Id) }
- Expected
+ Received
-   "X-Workspace-Id": "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8",
+   "Content-Type": "application/json",
 ❯ src/assistant/runtime/memory-recall.test.ts:43:58
```

The failure is the test's own expectation, shown above.

## Green

After `internal-api.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/memory-recall.test.ts > recall carries the caller's workspace (the real invoker) > sends X-Workspace-Id with the recall in a workspace 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/assistant/runtime/memory-recall.test.ts > recall carries the caller's workspace (the real invoker) > sends X-Workspace-Id with the recall in a workspace 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/assistant/runtime/memory-recall.test.ts > recall carries the caller's workspace (the real invoker) > sends X-Workspace-Id with the recall in a workspace 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

## Reasons

- **Tests the item.** Sends X-Workspace-Id with the recall in a workspace.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a domain call (the recall's too) never sends the caller's workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
