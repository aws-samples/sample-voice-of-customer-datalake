---
item: 7.247.00
test: voc-datalake/lambda/stream/src/assistant/tools/guidance.mutation.test.ts::buildToolGuidance > names in the setup reads line only the reads the caller has (no get_source_run for a non-administrator)
digest: a8da12fb65dab87fdf4dfb0bc924e7d0eb1e7be6279803e606ae8b3f782fc58e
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/guidance.mutation.test.ts -t '^buildToolGuidance > names in the setup reads line only the reads the caller has \(no get_source_run for a non-administrator\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

The setup reads line names every read, ones the caller lacks too.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
@@ -258,7 +258,7 @@
 ] as const;
 
 export function setupReadsGuidance(names: ReadonlySet<string>): string {
-  const offered = SETUP_READS.filter(([name]) => names.has(name)).map(([, said]) => said);
+  const offered = SETUP_READS.map(([, said]) => said);
   return `- What is set up and running: ${offered.join(', ')}. Asked when something last ran or whether anything is `
     + 'running, read these before answering, and never ask the user for an execution id. Read them too before '
     + 'proposing a new source or import, and never set up again one that already exists.';
```

## Red

```
     × names in the setup reads line only the reads the caller has (no get_source_run for a non-administrator) 14ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > names in the setup reads line only the reads the caller has (no get_source_run for a non-administrator)
AssertionError: expected '- What is set up and running: list_sc…' not to contain 'get_source_run'
Expected: "get_source_run"
Received: "- What is set up and running: list_scrapers (scrapers, app connectors, review pages), get_scraper_status (a scraper’s latest run), get_source_run (one run by execution_id), list_source_runs (when each source last ran by hand, whether one is running: no execution id needed; scheduled imports leave no run), list_import_runs (the recent import runs). Asked when something last ran or whether anything is running, read these before answering, and never ask the user for an execution id. Read them too before proposing a new source or import, and never set up again one that already exists."
 ❯ src/assistant/tools/guidance.mutation.test.ts:130:22
```

The failure is the test's own expectation, shown above.

## Green

After `guidance.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > names in the setup reads line only the reads the caller has (no get_source_run for a non-administrator) 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > names in the setup reads line only the reads the caller has (no get_source_run for a non-administrator) 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/tools/guidance.mutation.test.ts > buildToolGuidance > names in the setup reads line only the reads the caller has (no get_source_run for a non-administrator) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Names in the setup reads line only the reads the caller has (no get_source_run for a non-administrator).
- **Real path.** The real tools (`server/source-tools.ts`, `server/workspace.ts`, the registry, the guidance and the internal invoker) over the suite's fake deps and fake domain routes; nothing of the rules under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the setup reads line names every read, ones the caller lacks too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
