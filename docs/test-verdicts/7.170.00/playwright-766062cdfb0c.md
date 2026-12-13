---
item: 7.170.00
test: voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts::erasure by email: the prioritization ballots > the verified account's ballots are erased and the row says how many
digest: 85ae32e5107f9f22fedd0344e8314c2abf68b6950282db6da955cd9d154434c7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---
## Item

An erasure by email reaches the prioritization board's ballots: the person's ballots are deleted, on the deployment's board and every workspace's (a workspace's own erasure: its board only).

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts -g '(^| )erasure by email: the prioritization ballots the verified account'"'"'s ballots are erased and the row says how many$'
```

Run on the dev mock of a scratch tree whose files were made equal to ad1817090 (the `tree` above), through the
repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder
with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree
was not edited.

## Break

The job's details never show the ballots' count: the counter key for `board_ballots_erased` is null in `erasureParts.tsx` (the earlier verdict's own break, on today's lines: the counters list gained a line inside its context).

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
@@ -1,1 +1,1 @@
-  board_ballots_erased: 'counters.boardBallots',
+  board_ballots_erased: null, // voc-eval break
```

## Red

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:65:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many
  1) [admin] › tests/erasure-board-ballots.spec.ts:65:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many 
    Error: erasure-board-ballots-01-erased: <out>/screens/admin-dark-erasure-board-ballots-01-erased.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    +   "Error: expect(locator).toBeVisible() failed",
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
    Error Context: <out>/artifacts/erasure-board-ballots-eras-de17f-d-and-the-row-says-how-many-admin/error-context.md
  1 failed
    [admin] › tests/erasure-board-ballots.spec.ts:65:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many 
```

The spec's own assertion failed, shown above: `assertStep` gathered the step's count line's `toBeVisible`, on the drawn page: the row reads Completed without the ballots' count.

## Green

After `erasureParts.tsx` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with
no retry:

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:65:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many
  1 passed (9.3s)
```

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:65:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many
  1 passed (9.3s)
```

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:65:3 › erasure by email: the prioritization ballots › the verified account's ballots are erased and the row says how many
  1 passed (9.3s)
```

## Reasons

- **tests_item**: the step is the item's rule as the admin meets it: an erasure by email of the verified account completes, and its row says how many of its prioritization ballots it erased.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock, driven through the page; what it
  asserts is the app's own (its rows, its request headers).
- **fails_on_break**: with the break above the spec fails at its own assertion, after the page drew.
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; the break changes only
  the product line above.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock; the mock run's one project is admin, so its skip (Administration is the admin's) does not fire.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval/147: 7.582.00 added a step to this test's spec, which moved its digest. The Break is the earlier verdict's own, on today's lines; the Command, Red and Green above are this run's.
