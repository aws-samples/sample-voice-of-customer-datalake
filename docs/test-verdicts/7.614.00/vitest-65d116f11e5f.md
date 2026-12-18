---
item: 7.614.00
test: voc-datalake/frontend/src/pages/Scrapers/JsonUploadModal.test.tsx::JsonUploadModal help > says a Redact or Summary only source keeps no author, as the CSV help does (7.614.00)
digest: 2fc20d8217365f13da036e456caffb58dd86799e20606d41d506c109938d83bc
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Scrapers/JsonUploadModal.test.tsx -t '^JsonUploadModal help > says a Redact or Summary only source keeps no author, as the CSV help does \(7\.614\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The JSON help names no policy.

```diff
diff --git a/voc-datalake/frontend/src/pages/Scrapers/JsonUploadModal.tsx b/voc-datalake/frontend/src/pages/Scrapers/JsonUploadModal.tsx
--- a/voc-datalake/frontend/src/pages/Scrapers/JsonUploadModal.tsx
+++ b/voc-datalake/frontend/src/pages/Scrapers/JsonUploadModal.tsx
@@ -76,7 +76,6 @@
         <p><span className="font-medium text-text">timestamp</span> — {t('jsonUpload.fieldTimestamp')}</p>
         <p><span className="text-muted">{t('jsonUpload.optionalFields')}</span></p>
         <p className="text-muted">{t('jsonUpload.templateNote')}</p>
-        <ImportPolicyNote className="text-muted" />
       </div>
     </div>
   )
```

## Red

```
     × says a Redact or Summary only source keeps no author, as the CSV help does (7.614.00) 114ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
 FAIL  src/pages/Scrapers/JsonUploadModal.test.tsx > JsonUploadModal help > says a Redact or Summary only source keeps no author, as the CSV help does (7.614.00)
TestingLibraryElementError: Unable to find an element with the text: Each review follows the personal-data policy of Manual import: under Redact or Summary only, the author is not kept; under Redact, emails, phone numbers and similar details are replaced, and Summary only keeps no text.. This could 
 ❯ src/pages/Scrapers/JsonUploadModal.test.tsx:45:19
```

## Green

After `JsonUploadModal.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Scrapers/JsonUploadModal.test.tsx > JsonUploadModal help > says a Redact or Summary only source keeps no author, as the CSV help does (7.614.00) 114ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/pages/Scrapers/JsonUploadModal.test.tsx > JsonUploadModal help > says a Redact or Summary only source keeps no author, as the CSV help does (7.614.00) 113ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/pages/Scrapers/JsonUploadModal.test.tsx > JsonUploadModal help > says a Redact or Summary only source keeps no author, as the CSV help does (7.614.00) 113ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **Tests the item.** Says a Redact or Summary only source keeps no author, as the CSV help does (7.614.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the JSON help names no policy), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO).
