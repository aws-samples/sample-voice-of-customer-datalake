---
item: 7.582.00
test: voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts::erasure by email: the prioritization ballots > an engineering run's files are deleted and the row says how many (7.582.00)
digest: e40acbc2f24684c5d87a81b0261aef1a37b34f12df8c811631d731972f463899
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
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

The engineering bucket's erasure, part A (the owner's "Build it first", 2026-12-12; the Mac's answers of 2026-12-13 under the owner's "decide as recommended"; TENETS.md D5): an erasure by email delet…

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-board-ballots.spec.ts -g '(^| )erasure by email: the prioritization ballots an engineering run'"'"'s files are deleted and the row says how many \(7\.582\.00\)$'
```

Run on the dev mock of a scratch tree whose files were made equal to 3659d1933 (the `tree` above), through the
repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder
with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree
was not edited.

## Break

The job's details never show the engineering run files' count: the counter key for `engineering_objects_erased` is null in `erasureParts.tsx` (the earlier verdict's own break).

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
@@ -1,1 +1,1 @@
-  engineering_objects_erased: 'counters.engineeringObjects',
+  engineering_objects_erased: null, // voc-eval break
```

## Red

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:102:3 › erasure by email: the prioritization ballots › an engineering run's files are deleted and the row says how many (7.582.00)
  1) [admin] › tests/erasure-board-ballots.spec.ts:102:3 › erasure by email: the prioritization ballots › an engineering run's files are deleted and the row says how many (7.582.00) 
    Error: erasure-board-ballots-03-engineering-files: <out>/screens/admin-dark-erasure-board-ballots-03-engineering-files.png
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
    Error Context: <out>/artifacts/erasure-board-ballots-eras-cce8f-row-says-how-many-7-582-00--admin/error-context.md
  1 failed
    [admin] › tests/erasure-board-ballots.spec.ts:102:3 › erasure by email: the prioritization ballots › an engineering run's files are deleted and the row says how many (7.582.00) 
```

The spec's own assertion failed, shown above: `assertStep` gathered the step's count line's `toBeVisible`, on the drawn page: the row reads Completed without the engineering run files' count.

## Green

After `erasureParts.tsx` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with
no retry:

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:102:3 › erasure by email: the prioritization ballots › an engineering run's files are deleted and the row says how many (7.582.00)
  1 passed (9.6s)
```

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:102:3 › erasure by email: the prioritization ballots › an engineering run's files are deleted and the row says how many (7.582.00)
  1 passed (9.6s)
```

```
[1/1] [admin] › tests/erasure-board-ballots.spec.ts:102:3 › erasure by email: the prioritization ballots › an engineering run's files are deleted and the row says how many (7.582.00)
  1 passed (9.6s)
```

## Reasons

- **tests_item**: the step is the item's rule as the admin meets it: an erasure by email of an account that started an ended engineering run completes, and its row says how many versions of the run's files it deleted, with no follow-up.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock, driven through the page; what it
  asserts is the app's own (its rows, its request headers).
- **fails_on_break**: with the break above the spec fails at its own assertion, after the page drew.
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; the break changes only
  the product line above.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock; the mock run's one project is admin, so its skip (Administration is the admin's) does not fire.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e): 7.600.00 added two steps to this test's spec, which moved its digest. The Break is the earlier verdict's own; the Command, Red and Green above are this run's.
