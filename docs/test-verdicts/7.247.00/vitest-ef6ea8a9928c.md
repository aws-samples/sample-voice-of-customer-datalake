---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/setup-reads.test.ts::list_import_runs (the recent import runs, administrators) > reads the runs for a deployment administrator who is a verified member, as the API lists them, without who ran them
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/setup-reads.test.ts -t '^list_import_runs \(the recent import runs, administrators\) > reads the runs for a deployment administrator who is a verified member, as the API lists them, without who ran them$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

An import run answers every field the API gives (who ran it too).

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/workspace.ts
@@ -320,7 +320,7 @@
 function importRun(record: Record<string, unknown>): Record<string, unknown> {
   const counts = isRecord(record.counts) ? record.counts : {};
   return {
-    ...pick(record, IMPORT_RUN_FIELDS, 200),
+    ...record,
     counts: Object.fromEntries(IMPORT_RUN_COUNTS.map((name) => [name, countOf(counts[name])])),
     warning_count: countOf(record.warning_count),
     error_count: countOf(record.error_count),
```

## Red

```
     × reads the runs for a deployment administrator who is a verified member, as the API lists them, without who ran them 21ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/assistant/tools/server/setup-reads.test.ts > list_import_runs (the recent import runs, administrators) > reads the runs for a deployment administrator who is a verified member, as the API lists them, without who ran them
AssertionError: expected { count: 1, runs: [ { …(14) } ] } to strictly equal { count: 1, runs: [ { …(9) } ] }
- Expected
+ Received
+       "actor": "sub-1",
+       "actor_email": "admin@example.com",
+       "finished_at": "",
+       "raw_s3_key": "raw/csv_upload/x.csv",
+       "truncated": false,
 ❯ src/assistant/tools/server/setup-reads.test.ts:67:40
```

The failure is the test's own expectation, shown above.

## Green

After `workspace.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > list_import_runs (the recent import runs, administrators) > reads the runs for a deployment administrator who is a verified member, as the API lists them, without who ran them 24ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > list_import_runs (the recent import runs, administrators) > reads the runs for a deployment administrator who is a verified member, as the API lists them, without who ran them 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/tools/server/setup-reads.test.ts > list_import_runs (the recent import runs, administrators) > reads the runs for a deployment administrator who is a verified member, as the API lists them, without who ran them 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Reads the runs for a deployment administrator who is a verified member, as the API lists them, without who ran them.
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an import run answers every field the API gives (who ran it too)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
