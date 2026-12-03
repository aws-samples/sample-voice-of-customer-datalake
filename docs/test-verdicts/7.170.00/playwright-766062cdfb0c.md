---
item: 7.170.00
test: voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts::erasure by email: the prioritization ballots > the verified account's ballots are erased and the row says how many
digest: 3c80ace76f00848eaae93d9badbe789bd4d2140bc9c0052b76aba65f4205d0db
verdict: ACCEPT
evaluator: voc-eval/147
author: voc-mp-c/author
sha: f08e07090
tree: 2490cd91f8e653d3b27b4d7d26bc27e46d22f2d2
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

Re-recorded on the dev mock of a scratch tree whose `voc-datalake/frontend` equals 7.239.00's carry's staged tree (the `tree` above), through the repository's own `scripts/mock-e2e.sh` (a fresh mock and vite each run), its Playwright command narrowed by `-g` to this test (its title after the apostrophe), `--retries=0`, one worker. The author's tree was not edited. Recorded at f08e07090, the carry's base.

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
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:61:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many
  1) [admin] › tests/erasure-board-ballots.spec.ts:61:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toBeVisible() failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/erasure-board-ballots.spec.ts:61:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many
```

The step's own `toBeVisible()` on the ballots' counter failed, and the spec's `assertStep` reported it.

## Green

Restored from a byte copy (compared equal), then three runs, each on a fresh mock and vite, with no retry:

```
  1 passed (11.2s)
```

```
  1 passed (10.3s)
```

```
  1 passed (10.8s)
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

**Re-recorded** by voc-eval/147 on voc-lead's carry of voc-mp-d's b1a141c87 as 7.239.00 (tree 2490cd91, at f08e07090): the spec's dialog lookup moved to `dialogNamed`, which moved its digest; the test is unchanged. The Break is the record's own; Red and Green are this run's.
