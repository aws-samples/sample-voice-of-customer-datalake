---
item: 7.600.00
test: voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts::erasure by email: the prioritization ballots > a run held back by a live child is counted apart, its holder named, and a later erasure resolves it (7.591.00)
digest: e40acbc2f24684c5d87a81b0261aef1a37b34f12df8c811631d731972f463899
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Train 63 (7.600.00, voc-mp-g's working 7.621.00): two dev-mock steps in erasure-board-ballots.spec.ts that prove the erasure panel's two newer rows end to end: 7.591.00's run held back by a live child (its row reads "Completed: run again", counts the run held, names the holding run, and a later erasure resolves it) and 7.588.00's voice sessions deleted and counted.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts -g '(^| )erasure by email: the prioritization ballots a run held back by a live child is counted apart, its holder named, and a later erasure resolves it \(7\.591\.00\)$'
```

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each
run; its Playwright command this one, from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and
`--reporter=line --retries=0` appended: no retry; the switched pass runs nothing). At voc-lead's train 63 commit 3659d1933, in a scratch tree whose files were made equal to it.

## Break

The job row no longer shows the count of engineering runs held back by a live child (its counter's label mapped to none), so a person can't see that runs were left as they were. Mine, in the frontend's product code. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
@@ -1,1 +1,1 @@
-  engineering_runs_held_by_child: 'counters.engineeringRunsHeld',
+  engineering_runs_held_by_child: null, // voc-eval2 break
```

## Red

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:116:3 › erasure by email: the prioritization ballots › a run held back by a live child is counted apart, its holder named, and a later erasure resolves it (7.591.00)
  1) [admin] › tests/erasure-board-ballots.spec.ts:116:3 › erasure by email: the prioritization ballots › a run held back by a live child is counted apart, its holder named, and a later erasure resolves it (7.591.00) 
    Error: erasure-board-ballots-04-held-by-child: <e2e-out>/screens/admin-dark-erasure-board-ballots-04-held-by-child.png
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
    Error Context: <e2e-out>/artifacts/erasure-board-ballots-eras-fb4f3-asure-resolves-it-7-591-00--admin/error-context.md
  1 failed
    [admin] › tests/erasure-board-ballots.spec.ts:116:3 › erasure by email: the prioritization ballots › a run held back by a live child is counted apart, its holder named, and a later erasure resolves it (7.591.00) 
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:116:3 › erasure by email: the prioritization ballots › a run held back by a live child is counted apart, its holder named, and a later erasure resolves it (7.591.00)
  1 passed (17.7s)
```

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:116:3 › erasure by email: the prioritization ballots › a run held back by a live child is counted apart, its holder named, and a later erasure resolves it (7.591.00)
  1 passed (17.7s)
```

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:116:3 › erasure by email: the prioritization ballots › a run held back by a live child is counted apart, its holder named, and a later erasure resolves it (7.591.00)
  1 passed (17.7s)
```

## Reasons

- **tests_item**: the step is the item's rule for its row: what the erasure panel shows a person for this case, end to
  end from the erasure's start to its drawn row.
- **real_path**: it drives the real SPA on the dev mock, the erasure started from Administration's own panel and the
  mock's worker walking its phases; what it asserts is the row the panel draws.
- **fails_on_break**: with the break above the step fails at its own `expect(held.getByText('Engineering runs left as they were because a run they restarted is still under way (run the erasure again once it ends): 1')).toBeVisible()`, after `Completed: run again` passed on the drawn row.
- **not_tautology**: the expected texts are the test's own literals (common.json's words); the break changes only the
  product line above, never the mock or the spec.
- **stable_3x**: three green runs on the tree as it is (the break restored from a byte copy, compared equal), each on a
  fresh mock and Vite, with no retry.
- **runs_in_gate**: a Playwright test of the mock e2e step's first pass, named by itself; its skip (Administration is the
  admin's) does not fire in the mock run's one admin project.
