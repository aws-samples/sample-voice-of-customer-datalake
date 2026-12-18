---
item: 7.614.00
test: voc-datalake/frontend/src/pages/Scrapers/ManualImportModal.test.tsx::ManualImportModal > when modal is open - input step > says under the paste box that a Redact or Summary only source keeps no author (7.614.00)
digest: 4f4d17e018e4984e520672021af725cc8a1352429c19d81d7186b64a6670b68e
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Scrapers/ManualImportModal.test.tsx -t '^ManualImportModal > when modal is open - input step > says under the paste box that a Redact or Summary only source keeps no author \(7\.614\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The paste dialog names no policy.

```diff
diff --git a/voc-datalake/frontend/src/pages/Scrapers/ManualImportModal.tsx b/voc-datalake/frontend/src/pages/Scrapers/ManualImportModal.tsx
--- a/voc-datalake/frontend/src/pages/Scrapers/ManualImportModal.tsx
+++ b/voc-datalake/frontend/src/pages/Scrapers/ManualImportModal.tsx
@@ -104,7 +104,6 @@
           className={`input resize-none ${isOverLimit ? 'border-danger' : ''}`}
         />
         {isOverLimit ? <p className="mt-1 text-sm text-danger">{t('manualImport.exceedsMax', { max })}</p> : null}
-        <ImportPolicyNote id={`${id}-policy`} className="mt-1 text-xs text-muted" />
       </div>
 
       {processingError != null && processingError !== '' ? <div className="p-3 bg-danger-subtle border border-danger/30 rounded-lg text-sm text-danger flex items-start gap-2">
```

## Red

```
       × says under the paste box that a Redact or Summary only source keeps no author (7.614.00) 120ms
 Test Files  1 failed (1)
      Tests  1 failed | 52 skipped (53)
 FAIL  src/pages/Scrapers/ManualImportModal.test.tsx > ManualImportModal > when modal is open - input step > says under the paste box that a Redact or Summary only source keeps no author (7.614.00)
TestingLibraryElementError: Unable to find an element with the text: Each review follows the personal-data policy of Manual import: under Redact or Summary only, the author is not kept; under Redact, emails, phone numbers and similar details are replaced, and Summary only keeps no text.. This could 
 ❯ src/pages/Scrapers/ManualImportModal.test.tsx:109:21
```

## Green

After `ManualImportModal.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Scrapers/ManualImportModal.test.tsx > ManualImportModal > when modal is open - input step > says under the paste box that a Redact or Summary only source keeps no author (7.614.00) 129ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/pages/Scrapers/ManualImportModal.test.tsx > ManualImportModal > when modal is open - input step > says under the paste box that a Redact or Summary only source keeps no author (7.614.00) 121ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/pages/Scrapers/ManualImportModal.test.tsx > ManualImportModal > when modal is open - input step > says under the paste box that a Redact or Summary only source keeps no author (7.614.00) 130ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

## Reasons

- **Tests the item.** Says under the paste box that a Redact or Summary only source keeps no author (7.614.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the paste dialog names no policy), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO).
