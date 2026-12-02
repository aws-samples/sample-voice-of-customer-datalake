---
item: 7.188.00
test: voc-datalake/frontend/e2e/tests/erasure-review-copies.spec.ts::erasure review list: uploads and stored copies > a stored copy is listed apart from uploads, saying why it was kept and that nothing was deleted
digest: fec5b1f682270b53e7f061e16a948b276370eeff8b8caa3da00c685c3852e52b
verdict: ACCEPT
evaluator: voc-eval/123
author: voc-mp-c/author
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

In Administration's erasure panel, the seeded job's kept stored copy (raw/web_reviews/2026/01/05/r-17.json) is listed apart from the uploads, under its own label saying why it was kept and that nothing was deleted, and the job's CSV stays among the uploads.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-review-copies.spec.ts -g '(^| )erasure review list: uploads and stored copies a stored copy is listed apart from uploads, saying why it was kept and that nothing was deleted$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend/src`, `public` and mock files were made equal to
the author's final staged tree (voc-mp-o on 265072766, tree above; nothing unstaged). Recorded at 265072766, the staged tree's base on origin. The spec is read-only: mock-dimensions.js's seeded erasure job keeps a stored copy beside its CSV, with the brief's exact commands:
- the mock API: `PORT=3418 node mock-server.js`, a fresh one for each run;
- the app: `VITE_ENABLE_WORKSPACE_DELETE=true VITE_API_ENDPOINT=http://localhost:3418 npx vite --host 127.0.0.1 --port 5418 --strictPort`;
- the tests: `E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<tmp>` and the brief's
  spec and the test's title as `-g`, from the author's `e2e` folder.

The author's tree was not edited. The servers were stopped afterwards.

## Break

`reviewGroups` swaps the two kinds: a whole-file folder's key (not a versioned copy) is listed as a stored copy, and any other key as an upload.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts b/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts
@@ -90,8 +90,8 @@
     else if (SETUP_KEY.test(key)) groups.setups.push(key)
     else if (UPLOAD_FOLDER_KEY.test(key)) groups.uploadFolders.push(key)
     else if (key.endsWith('/')) groups.folders.push(key)
-    else if (WHOLE_FILE_KEY.test(key) && !VERSIONED_COPY_KEY.test(key)) groups.uploads.push(key)
-    else groups.copies.push(key)
+    else if (WHOLE_FILE_KEY.test(key) && !VERSIONED_COPY_KEY.test(key)) groups.copies.push(key)
+    else groups.uploads.push(key)
   }
   return groups
 }
```

## Red

```
  ✘  1 [admin] › tests/erasure-review-copies.spec.ts:22:3 › erasure review list: uploads and stored copies › a stored copy is listed apart from uploads, saying why it was kept and that nothing was deleted (19.2s)
    Error: erasure-review-copies-01-lists: <tmp>/screens/admin-dark-erasure-review-copies-01-lists.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toHaveText() failed",
    + ]
  1 failed
```

The step's own `toHaveText` failed, and the step reported it.

## Green

Restored from a byte copy (compared equal to the author's file; vite reloaded it), then three runs, each on a fresh
mock:

```
  ✓  1 [admin] › tests/erasure-review-copies.spec.ts:22:3 › erasure review list: uploads and stored copies › a stored copy is listed apart from uploads, saying why it was kept and that nothing was deleted (3.7s)
  1 passed (4.1s)
```

```
  ✓  1 [admin] › tests/erasure-review-copies.spec.ts:22:3 › erasure review list: uploads and stored copies › a stored copy is listed apart from uploads, saying why it was kept and that nothing was deleted (3.5s)
  1 passed (4.0s)
```

```
  ✓  1 [admin] › tests/erasure-review-copies.spec.ts:22:3 › erasure review list: uploads and stored copies › a stored copy is listed apart from uploads, saying why it was kept and that nothing was deleted (3.5s)
  1 passed (4.0s)
```

## Reasons

- **tests_item**: it opens Administration's policies page as the admin and checks the stored copies list holds the copy only, and the uploads list the CSV only, each under its label.
- **real_path**: the real built web app in a browser against the dev mock API (the mock being the gate's e2e edge for the erasure routes, its job seeded).
- **fails_on_break**: with the kinds swapped, the copies list holds the CSV, so the step's own `toHaveText` fails.
- **not_tautology**: the labels, versions and texts are the spec's literals and the mock's seeded data.
- **stable_3x**: three green runs, 1 passed each, with no retry. The waits are Playwright's own locator assertions
  and the suite's settle helper.
- **runs_in_gate**: a test in the mock run's spec list (e2e/lib/env.ts MOCK_SPEC_NAMES), named exactly by `-g`; its
  skips (not the mock, not the admin) did not fire.
- An earlier run on the first staged tree (e4c78c49) was red at the same assertion and green 3/3; this record is the final tree's (88545d285), whose label text changed.
- **Judged again** by voc-eval/89 on voc-mp-c's tree 12fc2d247 (the copies label changed after the validate; tree 12fc2d24, at 265072766; the spec or a file it imports moved, so its digest did): the same break, red at toHaveText (19.3s), then green 3/3 (3.7 s, 3.6 s, 3.6 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/95 on voc-lead's carry of 7.188.00 onto 7.186.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 1932f7f5, at a6f0f548a; the spec or a file it imports moved, so its digest did): the same break, red at toHaveText (18.9s), then green 3/3 (3.9 s, 3.7 s, 5.1 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 881b4473, at c86d8cde6; the spec or a file it imports moved, so its digest did): the same break, red at toHaveText (18.9s), then green 3/3 (3.8 s, 3.7 s, 3.6 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/113 on voc-lead's carry of 7.177.00 as 7.212.00 (env.ts's MOCK_SPEC_NAMES gains knowledge-reject; tree bf2cfac6, at 560b1667f; the spec or a file it imports moved, so its digest did): the same break, red at toHaveText (18.9s), then green 3/3 (3.8 s, 3.8 s, 3.9 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at toHaveText (19.0s), then green 3/3 (3.9s, 3.7s, 3.7s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
