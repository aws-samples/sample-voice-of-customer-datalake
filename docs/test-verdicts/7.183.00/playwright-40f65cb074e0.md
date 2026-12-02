---
item: 7.183.00
test: voc-datalake/frontend/e2e/tests/csv-dataset-update.spec.ts::csv dataset update > the same file again links its unchanged rows to it, in the answer and the history
digest: 81cd4c6b6f197ad79dd0976384c3a8db4f9fa9939092a191586fae8a6b1871b6
verdict: ACCEPT
evaluator: voc-eval/123
author: voc-mp-b/author
sha: e60e59184
tree: 862d772b2e71e1125d6e6933e3c0e0643428151d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---
## Item

A CSV dataset upload's unchanged rows link the file it archived. An admin who uploads the same file again sees how
many rows were queued to link to it in the upload's answer (`links_queued`), and the run's details in the import
history say it beside "Unchanged rows queued to link to this file".

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/csv-dataset-update.spec.ts -g '(^| )csv dataset update the same file again links its unchanged rows to it, in the answer and the history$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend/src`, `public` and mock files were made equal to
the author's commit (5ba581b1e, tree above), with the brief's exact commands:
- the mock API: `PORT=3418 node mock-server.js`, a fresh one for each run;
- the app: `VITE_ENABLE_WORKSPACE_DELETE=true VITE_API_ENDPOINT=http://localhost:3418 npx vite --host 127.0.0.1 --port 5418 --strictPort`;
- the tests: `E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<tmp>` and the brief's
  spec and `-g`, from the author's `e2e` folder.

The author's tree was not edited. The servers were stopped afterwards. Recorded at c0f32e83c, the origin ancestor this
release's base (7.158.00) is recorded at.

## Break

In the page, the run's links row shows the run's imported count instead of `links_queued`, in the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Scrapers/ImportRunDetail.tsx
+++ b/voc-datalake/frontend/src/pages/Scrapers/ImportRunDetail.tsx
@@ -52,7 +52,7 @@
       {run.links_queued !== null && (
         <div className="col-span-2 sm:col-span-5">
           <dt className="text-muted">{t('importHistory.detail.linksQueued')}</dt>
-          <dd>{formatCount(run.links_queued, i18n.language)}</dd>
+          <dd>{formatCount(run.counts.imported, i18n.language)}</dd>
         </div>
       )}
```

## Red

```
  ✘  1 [admin] › tests/csv-dataset-update.spec.ts:124:3 › csv dataset update › the same file again links its unchanged rows to it, in the answer and the history (19.0s)
    Error: csv-dataset-links: <tmp>/screens/admin-dark-csv-dataset-links.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toHaveText(expected) failed",
    + ]
  1 failed
```

The step's own `toHaveText('2')` on the links row failed, and the step reported it (a second run of the break: the
same, 18.9 s).

## Green

Restored from a byte copy (compared equal to the commit's file; vite reloaded it), then three runs, each on a fresh
mock:

```
  ✓  1 [admin] › tests/csv-dataset-update.spec.ts:124:3 › csv dataset update › the same file again links its unchanged rows to it, in the answer and the history (3.8s)
  1 passed (4.3s)
```

```
  ✓  1 [admin] › tests/csv-dataset-update.spec.ts:124:3 › csv dataset update › the same file again links its unchanged rows to it, in the answer and the history (3.2s)
  1 passed (3.6s)
```

```
  ✓  1 [admin] › tests/csv-dataset-update.spec.ts:124:3 › csv dataset update › the same file again links its unchanged rows to it, in the answer and the history (3.3s)
  1 passed (3.7s)
```

## Reasons

- **tests_item**: it uploads the same file twice for a dataset of its own and checks that the second answer says
  `links_queued` 2 (both rows with an id). Then it opens the newest run in the import history and checks that the
  details show "Unchanged rows queued to link to this file" with 2 beside it.
- **real_path**: the real built web app runs in a browser against the dev mock API, the mock being the gate's e2e
  edge for the import routes.
- **fails_on_break**: with another count in the row, the step's own `toHaveText('2')` fails, and the step reports it.
- **not_tautology**: the count, the label and the dataset are the spec's literals.
- **stable_3x**: three green runs, 1 passed each, with no flaky or retry count. The waits are Playwright's own
  locator assertions (one 500 ms settle, the suite's own, before the history's table is read).
- **runs_in_gate**: a test in the mock run's spec list, named exactly by `-g`; no skip fired on the mock.
- **Judged again** by voc-eval/85 on voc-mp-b's 7.175.00 commit 5bf865451 (e2e/lib/env.ts names one more mock spec; tree 0e5fa130, at c0f32e83c; the spec or a file it imports moved, so its digest did): the same break, red at toHaveText (18.5s), then green 3/3 (3.3 s, 3.3 s, 3.3 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/90 on voc-lead's carry of 7.159.00 as 7.183.00 (recorded in this tree for the first time; tree c34a0d85, at b60246511; the spec or a file it imports moved, so its digest did): the same break, red at toHaveText (18.7s), then green 3/3 (3.3 s, 3.3 s, 3.2 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/95 on voc-lead's carry of 7.188.00 onto 7.186.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 1932f7f5, at a6f0f548a; the spec or a file it imports moved, so its digest did): the same break, red at toHaveText (18.5s), then green 3/3 (4.1 s, 3.7 s, 3.5 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 881b4473, at c86d8cde6; the spec or a file it imports moved, so its digest did): the same break, red at toHaveText (18.6s), then green 3/3 (3.5 s, 3.4 s, 3.3 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/113 on voc-lead's carry of 7.177.00 as 7.212.00 (env.ts's MOCK_SPEC_NAMES gains knowledge-reject; tree bf2cfac6, at 560b1667f; the spec or a file it imports moved, so its digest did): the same break, red at toHaveText (18.6s), then green 3/3 (3.4 s, 3.3 s, 3.3 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at toHaveText (18.7s), then green 3/3 (3.4s, 3.2s, 3.3s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
