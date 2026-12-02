---
item: 7.170.00
test: voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts::erasure by email: the prioritization ballots > the verified account's ballots are erased and the row says how many
digest: 9ef016caa9e226db8a9960630f5e9255d69347b13557ec8a01a5c412006019fc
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

An erasure by email reaches the prioritization ballots: the retention worker erases the address's verified
account's ballots on every board (`BALLOT_ERASURE`, default `delete`; the audit trail is one record pair per job,
naming no board or row), and the erasure panel's job row says how many ("Prioritization ballots erased: N"), with
a follow-up only when an account held the address unverified.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts -g '(^| )erasure by email: the prioritization ballots the verified account'"'"'s ballots are erased and the row says how many$'
```

Every run below selected this one test the same way, on the dev mock on its own port pair: the mock
(`PORT=3418 node mock-server.js`) and the web app (`npx vite --port 5418 --strictPort`, its API at the mock) started
from the `voc-datalake/frontend` of a scratch tree whose `src`, `public`, `scripts` and top-level files (the mock's
among them) were made equal to the author's staged tree (085924a5; only the version in package.json and its lock
differ), and Playwright from the author's `voc-datalake/frontend/e2e` (the one place its dependencies are installed;
nothing there was edited, and its output went to a scratch folder):
`E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<scratch> npx playwright test tests/erasure-board-ballots.spec.ts -g "the verified account's ballots are erased and the row says how many"`.
The mock keeps its jobs for its process, so it was started fresh for every run. Recorded at 15c51a36e (origin, a
parent of the author's merge), as the author asked. It went green once before the break.

## Break

The erasure panel's job row no longer shows the ballots' counter (its label key dropped, as the counters the panel
does not show).

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
@@ -108,7 +108,7 @@
   agent_memory_people_erased: 'counters.agentMemoryErased',
   agent_memory_people_refused: 'counters.agentMemoryRefused',
   agent_memory_accounts_not_erased: null,
-  board_ballots_erased: 'counters.boardBallots',
+  board_ballots_erased: null,
   board_ballots_accounts_not_erased: null,
   engineering_rows_marked: 'counters.engineeringRows',
   project_ids_malformed: null,
```

## Red

```
  ✘  1 [admin] › tests/erasure-board-ballots.spec.ts:60:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many (50.5s)
    Error: erasure-board-ballots-01-erased: <scratch>/screens/admin-dark-erasure-board-ballots-01-erased.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toBeVisible() failed",
    + ]
  1 failed
```

The step's one failing expectation is the counter's: the row never shows "Prioritization ballots erased: 2" within the step's 45 s wait (the run took 50.5 s), which the spec collects through its `assertStep` helper. The file was
restored and compared with `cmp` after the run.

## Green

After `erasureParts.tsx` was copied back and compared byte-identical to the staged file (a fresh mock for each run):

```
  ✓  1 [admin] › tests/erasure-board-ballots.spec.ts:60:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many (8.8s)
  1 passed (9.3s)
```

```
  ✓  1 [admin] › tests/erasure-board-ballots.spec.ts:60:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many (8.8s)
  1 passed (9.3s)
```

```
  ✓  1 [admin] › tests/erasure-board-ballots.spec.ts:60:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many (8.8s)
  1 passed (9.3s)
```

## Reasons

- **Tests the item.** Through the real page, an administrator erases by email the address of the mock's verified
  account with two ballots; the job runs through the worker's phases (the mock walks one a poll, `board_ballots`
  among them), and its row must read "Prioritization ballots erased: 2", "Completed", with no follow-up.
- **Real path.** The real web build in a browser against the dev mock, the e2e suite's mock lane; the request and the
  job's polling are real network calls to the mock.
- **Not a tautology.** The address, the count and the texts are literals; the row is read from the page.
- **Fails on the break.** With the counter not shown, the row's count never appears.
- **Stable.** Green 3/3, each on a fresh mock; Playwright's web-first expectations, no sleep.
- **Runs in the gate.** `brief` resolved the title; the spec is in the mock list and skips itself off the mock.
- **Judged again** by voc-eval/46 on the settled tree 085924a5 (the owner chose delete; the step renamed `-01-erased`, the assertions unchanged, so the digest moved): the same break, red at the counter's wait (50.5 s), and the Red and Green above are this run's.
- **Judged again** by voc-eval/67 on voc-lead's carry of 7.170.00 (tree 804db9ff, at 521b43e37; the spec or a file it imports moved, so its digest did): the same break, red at toBeVisible (49.7s), then green 3/3 (8.6 s, 8.5 s, 8.6 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/88 on voc-lead's carry of 7.158.00 as 7.182.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 3b498d62, at b8936e74e; the spec or a file it imports moved, so its digest did): the same break, red at toBeVisible (49.3s), then green 3/3 (8.6 s, 8.4 s, 8.4 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/95 on voc-lead's carry of 7.188.00 onto 7.186.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 1932f7f5, at a6f0f548a; the spec or a file it imports moved, so its digest did): the same break, red at toBeVisible (49.5s), then green 3/3 (8.8 s, 9.3 s, 9.1 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 881b4473, at c86d8cde6; the spec or a file it imports moved, so its digest did): the same break, red at toBeVisible (50.6s), then green 3/3 (9.5 s, 8.9 s, 9.3 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/113 on voc-lead's carry of 7.177.00 as 7.212.00 (env.ts's MOCK_SPEC_NAMES gains knowledge-reject; tree bf2cfac6, at 560b1667f; the spec or a file it imports moved, so its digest did): the same break, red at toBeVisible (49.5s), then green 3/3 (9.9 s, 13.5 s, 8.6 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at toBeVisible (49.4s), then green 3/3 (8.7s, 8.6s, 8.6s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
