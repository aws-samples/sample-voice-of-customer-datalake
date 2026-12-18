---
item: 7.614.00
test: voc-datalake/frontend/src/pages/Scrapers/CsvUploadModal.dataset.test.tsx::CsvUploadModal with a dataset name > refreshes the import history after the confirmed upload, never after the preview (7.614.00)
digest: 66f14edd1abe53905be01214b91d9eb871add923e117977f9c37a1a973a325b2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 227b080bb
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Scrapers/CsvUploadModal.dataset.test.tsx -t '^CsvUploadModal with a dataset name > refreshes the import history after the confirmed upload, never after the preview \(7\.614\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A CSV preview (which writes no run) refreshes the history.

```diff
diff --git a/voc-datalake/frontend/src/pages/Scrapers/useCsvUploadFlow.ts b/voc-datalake/frontend/src/pages/Scrapers/useCsvUploadFlow.ts
--- a/voc-datalake/frontend/src/pages/Scrapers/useCsvUploadFlow.ts
+++ b/voc-datalake/frontend/src/pages/Scrapers/useCsvUploadFlow.ts
@@ -53,7 +53,7 @@
     } finally {
       setBusy(false)
       // The upload ended, done or failed: its run is in the history now (a preview writes none).
-      if (!previewing) refreshImportHistory()
+      refreshImportHistory()  // voc-eval break
     }
   }, [preview, onImported, refreshImportHistory])
```

## Red

```
     × refreshes the import history after the confirmed upload, never after the preview (7.614.00) 265ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/pages/Scrapers/CsvUploadModal.dataset.test.tsx > CsvUploadModal with a dataset name > refreshes the import history after the confirmed upload, never after the preview (7.614.00)
AssertionError: expected "vi.fn()" to not be called at all, but actually been called 1 times
 ❯ src/pages/Scrapers/CsvUploadModal.dataset.test.tsx:98:36
```

## Green

After `useCsvUploadFlow.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Scrapers/CsvUploadModal.dataset.test.tsx > CsvUploadModal with a dataset name > refreshes the import history after the confirmed upload, never after the preview (7.614.00) 280ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/pages/Scrapers/CsvUploadModal.dataset.test.tsx > CsvUploadModal with a dataset name > refreshes the import history after the confirmed upload, never after the preview (7.614.00) 268ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/pages/Scrapers/CsvUploadModal.dataset.test.tsx > CsvUploadModal with a dataset name > refreshes the import history after the confirmed upload, never after the preview (7.614.00) 270ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** Refreshes the import history after the confirmed upload, never after the preview (7.614.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a CSV preview (which writes no run) refreshes the history), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO).
