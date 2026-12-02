---
item: 7.133.00
test: voc-datalake/frontend/e2e/tests/retention-windows.spec.ts::retention windows: the platform row > saving a window writes the platform row first, then profiles without windows
digest: 22de59f8161d3c171c96387a83bb8aa28ea073d86aaf5067da6c9a4eef1733e0
verdict: ACCEPT
evaluator: voc-eval/123
author: voc-m0c/author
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

The retention windows' platform home (3h-M0c): on the Sources page the deployment's editor shows each source's window
from the platform row. Save writes the windows first (`PUT /settings/retention-windows`, only when they changed), then
the profiles, which carry no window. After a reload the window shows from the platform row.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/retention-windows.spec.ts -g '(^| )retention windows: the platform row saving a window writes the platform row first, then profiles without windows$'
```

Every run below selected this one test the same way, on the dev mock on its own port pair: the mock
(`PORT=3418 node mock-server.js`) and the web app (`npx vite --port 5418 --strictPort`, its API at the mock) started
from `voc-datalake/frontend`, and from `voc-datalake/frontend/e2e`:
`E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<scratch> npx playwright test tests/retention-windows.spec.ts -g "saving a window writes the platform row first"`.
The test saves to the mock, which keeps its state in its process, so the mock was restarted fresh before every run. The
runs used the author's committed tree (d0d5f4874, tree 494f2e2d, working tree clean), the one place with this e2e
folder's dependencies installed; a byte copy of the broken file was taken right before the break, and the file was
compared with `cmp` against the committed blob after the restore. Recorded at d0d5f4874 (this release's own commit, on
origin), where the break's file exists. It went green once before the break.

## Break

The Sources page's save never writes the windows (`changed` is always false), so only the profiles are saved.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/SourcesManager.tsx b/voc-datalake/frontend/src/components/SourcesManager/SourcesManager.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/SourcesManager.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/SourcesManager.tsx
@@ -138,7 +138,7 @@
   const { stored } = save
   if (stored === null) return { settings: await sourceProfilesApi.saveSourceSettings(wire, scope), windows: null }
   const next = windowsToSave(wire.sources, stored, save.shown)
-  const changed = windowsText(next) !== windowsText(stored)
+  const changed = false
   const windows = changed ? await sourceProfilesApi.saveWindows(next) : [...stored]
   if (changed) save.written(windows)
   try {
```

## Red

```
  ✘  1 [admin] › tests/retention-windows.spec.ts:71:3 › retention windows: the platform row › saving a window writes the platform row first, then profiles without windows (6.3s)
    Error: retention-windows-02-save: <scratch>/screens/admin-dark-retention-windows-02-save.png
    expect(received).toEqual(expected) // deep equality
    - Array []
    + Array [
    +   "Error: the windows first, then the profiles",
    + ]
  1 failed
```

The step's first failing assertion is the requests' order (`expect(order, 'the windows first, then the
profiles').toEqual([...])`), which the spec collects through its `assertStep` helper.

## Green

After `SourcesManager.tsx` was copied back and compared byte-identical to the committed file (a fresh mock for each
run):

```
  ✓  1 [admin] › tests/retention-windows.spec.ts:71:3 › retention windows: the platform row › saving a window writes the platform row first, then profiles without windows (7.4s)
  1 passed (8.1s)
```

```
  ✓  1 [admin] › tests/retention-windows.spec.ts:71:3 › retention windows: the platform row › saving a window writes the platform row first, then profiles without windows (7.0s)
  1 passed (7.5s)
```

```
  ✓  1 [admin] › tests/retention-windows.spec.ts:71:3 › retention windows: the platform row › saving a window writes the platform row first, then profiles without windows (5.9s)
  1 passed (6.4s)
```

## Reasons

- **Tests the item.** Through the real page the admin sets a source's window and saves. The test asserts the two
  requests' order (the windows' route first, then the sources'), that no profile sent carries a window, the platform
  row's windows, that no stored profile holds one, and the window shown again after a reload.
- **Real path.** The real web build in a browser against the dev mock, the e2e suite's mock lane.
- **Not a tautology.** The order, the window values and the texts are literals; the requests are observed on the
  network and the rows read back from the mock.
- **Fails on the break.** With the windows never written, the order check fails.
- **Stable.** Green 3/3, each on a fresh mock; Playwright's web-first expectations, no sleep.
- **Runs in the gate.** `brief` resolved the title; the spec is in the mock list (`e2e/lib/env.ts`).
- **Moved at M0c's carry** by voc-eval/32: recorded at d8e375dab on the carried tree 1884a770 (voc-mp-work), not rerun. Everything this test runs is byte-identical to the tree judged above: voc-datalake/frontend/src, frontend/e2e/tests and the frontend's top-level files (the dev mock among them) compared with cmp against d0d5f4874's tree, 0 differ. The break's file, SourcesManager.tsx, exists at d8e375dab.
- **Judged again** by voc-eval/67 on voc-lead's carry of 7.170.00 (tree 804db9ff, at 521b43e37; the spec or a file it imports moved, so its digest did): the same break, red at the step's own order check ("the windows first, then the profiles") (4.1s), then green 3/3 (5.9 s, 5.9 s, 5.9 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/88 on voc-lead's carry of 7.158.00 as 7.182.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 3b498d62, at b8936e74e; the spec or a file it imports moved, so its digest did): the same break, red at the step's own order check (4.1s), then green 3/3 (6.0 s, 5.9 s, 5.8 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/95 on voc-lead's carry of 7.188.00 onto 7.186.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 1932f7f5, at a6f0f548a; the spec or a file it imports moved, so its digest did): the same break, red at the step's own order check (4.7s), then green 3/3 (6.3 s, 6.3 s, 6.0 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 881b4473, at c86d8cde6; the spec or a file it imports moved, so its digest did): the same break, red at the step's own order check (4.3s), then green 3/3 (6.2 s, 6.0 s, 6.1 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/113 on voc-lead's carry of 7.177.00 as 7.212.00 (env.ts's MOCK_SPEC_NAMES gains knowledge-reject; tree bf2cfac6, at 560b1667f; the spec or a file it imports moved, so its digest did): the same break, red at the step's own order check (4.3s), then green 3/3 (6.1 s, 6.0 s, 6.0 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at the step's own `the windows first, then the profiles` check (5.8s), then green 3/3 (6.2s, 6.1s, 6.1s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
