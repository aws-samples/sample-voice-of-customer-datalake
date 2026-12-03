---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/setup-reads.test.ts::list_source_runs (when each source last ran, administrators) > answers the other sources when one source's read fails, that one unreadable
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/setup-reads.test.ts -t '^list_source_runs \(when each source last ran, administrators\) > answers the other sources when one source'"'"'s read fails, that one unreadable$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

A source whose read fails reads as never run, not unreadable.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/source-tools.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/source-tools.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/source-tools.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/source-tools.ts
@@ -138,7 +138,7 @@
     const settled = await Promise.allSettled(RUN_SOURCE_IDS.map((source) => deps.readRecentSourceRuns(source, 1, workspace)));
     const newest = settled.map((result, at) => {
       const source = RUN_SOURCE_IDS[at] ?? '';
-      return result.status === 'fulfilled' ? listedRun(source, result.value[0], now) : { source, status: 'unreadable' };
+      return result.status === 'fulfilled' ? listedRun(source, result.value[0], now) : { source, status: 'no_manual_run' };
     });
     return { content: jsonResult({ sources: newest, note: MANUAL_ONLY }) };
   });
```

## Red

```
     × answers the other sources when one source's read fails, that one unreadable 12ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/assistant/tools/server/setup-reads.test.ts > list_source_runs (when each source last ran, administrators) > answers the other sources when one source's read fails, that one unreadable
AssertionError: expected [ { …(2) }, { …(2) }, { …(2) }, …(3) ] to strictly equal ArrayContaining{…}
- Expected
+ Received
- ArrayContaining [
+ [
-     "source": "web_reviews",
-     "status": "unreadable",
+     "source": "app_reviews_ios",
+     "status": "no_manual_run",
+   },
+   {
+     "source": "app_reviews_android",
+     "status": "no_manual_run",
+   },
+   {
+     "source": "github_issues",
+     "status": "no_manual_run",
+     "status": "no_manual_run",
+   },
+   {
+     "source": "synthetic_reviews",
+     "status": "no_manual_run",
+   },
+   {
+     "source": "web_reviews",
 ❯ src/assistant/tools/server/setup-reads.test.ts:162:52
```

The failure is the test's own expectation, shown above.

## Green

After `source-tools.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > list_source_runs (when each source last ran, administrators) > answers the other sources when one source's read fails, that one unreadable 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > list_source_runs (when each source last ran, administrators) > answers the other sources when one source's read fails, that one unreadable 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > list_source_runs (when each source last ran, administrators) > answers the other sources when one source's read fails, that one unreadable 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Answers the other sources when one source's read fails, that one unreadable.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a source whose read fails reads as never run, not unreadable), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
