---
item: 7.600.00
test: voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts::erasure by email: the prioritization ballots > the voice sessions whose evidence cited the erased reviews are deleted and counted (7.588.00)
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts -g '(^| )erasure by email: the prioritization ballots the voice sessions whose evidence cited the erased reviews are deleted and counted \(7\.588\.00\)$'
```

Run on the dev mock of my scratch tree, through the repository's own `scripts/mock-e2e.sh` (a fresh mock and Vite each
run; its Playwright command this one, from the repository root, with the mock's ports in `E2E_SITE`/`E2E_API`, and
`--reporter=line --retries=0` appended: no retry; the switched pass runs nothing). At voc-lead's train 63 commit 3659d1933, in a scratch tree whose files were made equal to it.

## Break

The job row no longer shows how many voice sessions the erasure deleted (the counter's label mapped to none), so a person can't see the erasure reached them. Mine, in the frontend's product code. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
@@ -1,1 +1,1 @@
-  voice_sessions_erased: 'counters.voiceSessions',
+  voice_sessions_erased: null, // voc-eval2 break
```

## Red

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:144:3 › erasure by email: the prioritization ballots › the voice sessions whose evidence cited the erased reviews are deleted and counted (7.588.00)
  1) [admin] › tests/erasure-board-ballots.spec.ts:144:3 › erasure by email: the prioritization ballots › the voice sessions whose evidence cited the erased reviews are deleted and counted (7.588.00) 
    Error: erasure-board-ballots-06-voice-sessions: <e2e-out>/screens/admin-dark-erasure-board-ballots-06-voice-sessions.png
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
    Error Context: <e2e-out>/artifacts/erasure-board-ballots-eras-f5734-leted-and-counted-7-588-00--admin/error-context.md
  1 failed
    [admin] › tests/erasure-board-ballots.spec.ts:144:3 › erasure by email: the prioritization ballots › the voice sessions whose evidence cited the erased reviews are deleted and counted (7.588.00) 
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:144:3 › erasure by email: the prioritization ballots › the voice sessions whose evidence cited the erased reviews are deleted and counted (7.588.00)
  1 passed (11.3s)
```

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:144:3 › erasure by email: the prioritization ballots › the voice sessions whose evidence cited the erased reviews are deleted and counted (7.588.00)
  1 passed (11.2s)
```

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:144:3 › erasure by email: the prioritization ballots › the voice sessions whose evidence cited the erased reviews are deleted and counted (7.588.00)
  1 passed (11.2s)
```

## Reasons

- **tests_item**: the step is the item's rule for its row: what the erasure panel shows a person for this case, end to
  end from the erasure's start to its drawn row.
- **real_path**: it drives the real SPA on the dev mock, the erasure started from Administration's own panel and the
  mock's worker walking its phases; what it asserts is the row the panel draws.
- **fails_on_break**: with the break above the step fails at its own `expect(row.getByText('Voice sessions deleted, every version of their files (their evidence cited an erased review): 1')).toBeVisible()`.
- **not_tautology**: the expected texts are the test's own literals (common.json's words); the break changes only the
  product line above, never the mock or the spec.
- **stable_3x**: three green runs on the tree as it is (the break restored from a byte copy, compared equal), each on a
  fresh mock and Vite, with no retry.
- **runs_in_gate**: a Playwright test of the mock e2e step's first pass, named by itself; its skip (Administration is the
  admin's) does not fire in the mock run's one admin project.
