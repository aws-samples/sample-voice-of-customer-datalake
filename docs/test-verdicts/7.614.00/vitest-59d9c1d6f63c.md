---
item: 7.614.00
test: voc-datalake/frontend/src/pages/Scrapers/ImportPolicyNote.test.tsx::ImportPolicyNote > names the chosen source by its profile's label once the profiles are read
digest: 45912e4379aec173f59f64e933698f629b5e0248942cd4296bc04dedab9f1e9f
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Scrapers/ImportPolicyNote.test.tsx -t '^ImportPolicyNote > names the chosen source by its profile'"'"'s label once the profiles are read$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The note names the source's raw id, not its label.

```diff
diff --git a/voc-datalake/frontend/src/pages/Scrapers/ImportPolicyNote.tsx b/voc-datalake/frontend/src/pages/Scrapers/ImportPolicyNote.tsx
--- a/voc-datalake/frontend/src/pages/Scrapers/ImportPolicyNote.tsx
+++ b/voc-datalake/frontend/src/pages/Scrapers/ImportPolicyNote.tsx
@@ -19,5 +19,5 @@
 export default function ImportPolicyNote({ source = MANUAL_IMPORT_SOURCE, id, className }: ImportPolicyNoteProps) {
   const { t } = useTranslation('scrapers')
   const labels = useDisplayLabels()
-  return <p id={id} className={className}>{t('importPolicyNote', { source: labels.source(source) })}</p>
+  return <p id={id} className={className}>{t('importPolicyNote', { source: labels ? source : source })}</p>  // voc-eval break
 }
```

## Red

```
     × names the chosen source by its profile's label once the profiles are read 5019ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/pages/Scrapers/ImportPolicyNote.test.tsx > ImportPolicyNote > names the chosen source by its profile's label once the profiles are read
TestingLibraryElementError: Unable to find an element with the text: Each review follows the personal-data policy of Sales CSV: under Redact or Summary only, the author is not kept; under Redact, emails, phone numbers and similar details are replaced, and Summary only keeps no text.. This could be b
 ❯ src/pages/Scrapers/ImportPolicyNote.test.tsx:29:25
```

## Green

After `ImportPolicyNote.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Scrapers/ImportPolicyNote.test.tsx > ImportPolicyNote > names the chosen source by its profile's label once the profiles are read 28ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Scrapers/ImportPolicyNote.test.tsx > ImportPolicyNote > names the chosen source by its profile's label once the profiles are read 28ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Scrapers/ImportPolicyNote.test.tsx > ImportPolicyNote > names the chosen source by its profile's label once the profiles are read 28ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Names the chosen source by its profile's label once the profiles are read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the note names the source's raw id, not its label), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO).
