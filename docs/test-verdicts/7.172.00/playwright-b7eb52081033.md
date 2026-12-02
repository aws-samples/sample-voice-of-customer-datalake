---
item: 7.172.00
test: voc-datalake/frontend/e2e/tests/prioritization.spec.ts::prioritization and room voting > the setup button follows the board's own answer: the editor only to whom the save accepts
digest: 287dc0817d08ce8ee0b91c6ff71379567ac4a4e91a0c8778d70526e9b8668a85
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

The prioritization board answers `board_admin` from the routes' own gate, and the page follows it. "Scoring setup"
(the editor) is offered only to a caller the setup's save would accept. Anyone else is offered only "How scoring
works", read-only, with no "Save setup".

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/prioritization.spec.ts -g '(^| )prioritization and room voting the setup button follows the board'"'"'s own answer: the editor only to whom the save accepts$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend/src`, `public` and mock files were made equal to
the author's staged tree (6b5f0775; the tree above adds only this test's registry entry, and the spec and the web app
are unchanged), with the brief's exact commands:
- the mock API: `PORT=3418 node mock-server.js`, a fresh one for each run;
- the app: `VITE_ENABLE_WORKSPACE_DELETE=true VITE_API_ENDPOINT=http://localhost:3418 npx vite --host 127.0.0.1 --port 5418 --strictPort`;
- the tests: `E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<tmp>` and the brief's
  spec with `-g "setup button follows"`, from the author's `e2e` folder (one test matched).

The author's tree was not edited. The servers were stopped afterwards. Recorded at 15c51a36e, where this item's other
records are.

## Break

In the board's read, the page ignores the board's answer and always takes the caller for the board's admin, in the
scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Prioritization/prioritizationRead.ts
+++ b/voc-datalake/frontend/src/pages/Prioritization/prioritizationRead.ts
@@ -69,7 +69,7 @@
     /** Whether the board says this caller administers it (`board_admin`, the setup save's and the row delete's
      *  gate): only an explicit `true`. An older handler sends none, which offers neither control; the server still
      *  refuses either way. */
-    boardAdmin: data.board_admin === true,
+    boardAdmin: true,
     scores: normalizeScores(data.scores, axes),
     aggregates: normalizeAggregates(data.aggregates, axes),
   }
```

## Red

```
  ✘  1 [admin] › tests/prioritization.spec.ts:117:3 › prioritization and room voting › the setup button follows the board's own answer: the editor only to whom the save accepts (23.4s)
    Error: <tmp>/screens/admin-light-p3-prioritization-setup-gate.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toHaveCount(expected) failed",
    + ]
  1 failed
```

With the board answering `board_admin: false`, "Scoring setup" was still offered, so the step's own `toHaveCount(0)`
failed, and the step reported it.

## Green

Restored from a byte copy (compared equal to the staged file; vite reloaded it), then three runs, each on a fresh mock:

```
  ✓  1 [admin] › tests/prioritization.spec.ts:117:3 › prioritization and room voting › the setup button follows the board's own answer: the editor only to whom the save accepts (8.1s)
  1 passed (8.5s)
```

```
  ✓  1 [admin] › tests/prioritization.spec.ts:117:3 › prioritization and room voting › the setup button follows the board's own answer: the editor only to whom the save accepts (8.1s)
  1 passed (8.5s)
```

```
  ✓  1 [admin] › tests/prioritization.spec.ts:117:3 › prioritization and room voting › the setup button follows the board's own answer: the editor only to whom the save accepts (8.2s)
  1 passed (8.7s)
```

## Reasons

- **tests_item**: on the mock's own answer (`board_admin: true`) it opens "Scoring setup" and sees the editor. With the
  board's read intercepted to answer `board_admin: false` (the same admins-group caller on a board whose save would
  refuse them), it checks that "Scoring setup" is not offered, and that "How scoring works" opens read-only with no
  "Save setup".
- **real_path**: the real built web app runs in a browser against the dev mock API, the mock being the gate's e2e
  edge for the board routes. The one intercept changes only the field under test in the mock's real answer.
- **fails_on_break**: with the answer ignored, the editor is offered on `false`, and the step's own `toHaveCount(0)`
  fails.
- **not_tautology**: the buttons' and dialogs' names are the spec's literals, and `false` is the intercept's.
- **stable_3x**: three green runs, 1 passed each, with no flaky or retry count. The waits are Playwright's own
  locator assertions and the suite's settle helper.
- **runs_in_gate**: a test in the mock run's spec list, named exactly by `-g`. Its skip (not the mock, not the admin)
  did not fire.
- **Judged again** by voc-eval/73 on voc-lead's carry of 7.172.00 (tree b5fb145a, at a5c3253c3; the spec or a file it imports moved, so its digest did): the same break, red at toHaveCount (23.1s), then green 3/3 (8.2 s, 8.3 s, 8.3 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/88 on voc-lead's carry of 7.158.00 as 7.182.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 3b498d62, at b8936e74e; the spec or a file it imports moved, so its digest did): the same break, red at toHaveCount (23.2s), then green 3/3 (9.2 s, 9.2 s, 8.3 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/95 on voc-lead's carry of 7.188.00 onto 7.186.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 1932f7f5, at a6f0f548a; the spec or a file it imports moved, so its digest did): the same break, red at toHaveCount (22.8s), then green 3/3 (9.1 s, 8.1 s, 8.6 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 881b4473, at c86d8cde6; the spec or a file it imports moved, so its digest did): the same break, red at toHaveCount (22.9s), then green 3/3 (9.1 s, 8.3 s, 8.5 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/113 on voc-lead's carry of 7.177.00 as 7.212.00 (env.ts's MOCK_SPEC_NAMES gains knowledge-reject; tree bf2cfac6, at 560b1667f; the spec or a file it imports moved, so its digest did): the same break, red at toHaveCount (22.7s), then green on 6 of 7 runs: in the batch its first green run failed (its output was not kept, so its cause is not known) and the next two passed (12.0 s, 8.2 s); run alone 4 more times on fresh mocks, it passed all 4, with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at toHaveCount (23.0s), then green 3/3 (8.1s, 8.1s, 8.2s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
