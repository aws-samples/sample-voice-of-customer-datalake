---
item: 7.236.00
test: voc-datalake/frontend/e2e/tests/plan-retry.spec.ts::a failed plan step offers one retry > the failed step says why and offers its retry; the steps after it wait
digest: 6c29979c73d6cf8924b8b496999fdc8c411fb42c5c8c81d9fc0ad74861d80e79
verdict: ACCEPT
evaluator: voc-eval/144
author: voc-mp-d/author
sha: 71a653659
tree: c6e757b962b3f5928672a010b57fc91e22daebc6
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A failed plan step says why and offers one retry: its first failure pauses it on a retry card that shows its error and what it runs again, the steps after it waiting; Retry step runs it again and the plan goes on, Don't retry ends it with its error.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/plan-retry.spec.ts -g '(^| )a failed plan step offers one retry the failed step says why and offers its retry; the steps after it wait$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend` was made equal to the carry's staged tree (the
`tree` above), through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and vite for each run, on ports
of its own), its Playwright command narrowed to this test: `npx playwright test -c playwright.config.ts
--reporter=line --retries=0 --workers=1 -g '<the title>' tests/plan-retry.spec.ts`, from the scratch tree's
`e2e` folder. The author's tree was not edited; the servers were stopped after each run.

## Break

A failed step's retry offer is shown as a paused write's approval, not the retry's own card.

```diff
diff --git a/voc-datalake/frontend/src/assistant/planProgress/PlanStepRow.tsx b/voc-datalake/frontend/src/assistant/planProgress/PlanStepRow.tsx
--- a/voc-datalake/frontend/src/assistant/planProgress/PlanStepRow.tsx
+++ b/voc-datalake/frontend/src/assistant/planProgress/PlanStepRow.tsx
@@ -37,7 +37,7 @@
  * error, which the row already shows above the card: its body is the retry's own text, never `pending.reason`.
  */
 function approvalCopy(pending: PlanPending, tool: string, t: TFunction) {
-  if (pending.retry) {
+  if (false) {
     // Pinned: exactly the write the step tried. As planned: the plan's step again (its free fields written anew).
     const body = pending.pinned ? t('plan.retry.body') : t('plan.retry.bodyPlanned')
     const fields = pending.pinned ? t('plan.retry.fields') : t('plan.retry.fieldsPlanned')
```

## Red

```
[1/1] [admin] › tests/plan-retry.spec.ts:38:3 › a failed plan step offers one retry › the failed step says why and offers its retry; the steps after it wait
  1) [admin] › tests/plan-retry.spec.ts:38:3 › a failed plan step offers one retry › the failed step says why and offers its retry; the steps after it wait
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
    Error Context: ../../../.cache/mock-e2e/voc-eval-7236-t1-red/artifacts/plan-retry-a-failed-plan-s-774ac-try-the-steps-after-it-wait-admin/error-context.md
    ../../../.cache/mock-e2e/voc-eval-7236-t1-red/artifacts/plan-retry-a-failed-plan-s-774ac-try-the-steps-after-it-wait-admin/trace.zip
        npx playwright show-trace ../../../.cache/mock-e2e/voc-eval-7236-t1-red/artifacts/plan-retry-a-failed-plan-s-774ac-try-the-steps-after-it-wait-admin/trace.zip
  1 failed
    [admin] › tests/plan-retry.spec.ts:38:3 › a failed plan step offers one retry › the failed step says why and offers its retry; the steps after it wait
```

The step's own expectation failed, and the spec's `assertStep` reported it.

## Green

Restored from a byte copy (compared equal), then three runs, each on a fresh mock and vite, with no retry:

```
  1 passed (10.1s)
```

```
  1 passed (9.8s)
```

```
  1 passed (10.1s)
```

## Reasons

- **tests_item**: the plan's first step, failed once, shows its error and the retry card (what it runs again, Retry step and Don't retry) while the step after it waits: the item's "says why and offers one retry".
- **real_path**: the real app (vite over the scratch frontend) against the dev mock, whose plan `pl_0a1b2c3d4e5f`
  fails its first step once (mock-plans.js) and answers the approve and decline routes as the API does.
- **fails_on_break**: with the break, the test's own expectation fails at its own step.
- **not_tautology**: the card's words, the error and the step statuses are the spec's literals and the mock's plan.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`; the waits are Playwright's own locator
  assertions and the spec's poll timeout.
- **runs_in_gate**: a test in the mock run's spec list, named by `-g`, run alone on its own fresh mock (the describe
  is serial and the mock plan fails once a process); its skips (not the mock, not the admin) did not fire.
- **An earlier series, rerun:** in this test's first series of greens one run failed before any check of the item: the page showed "Failed to fetch dynamically imported module …/Agents.tsx" (the dev server, as the mock control run on origin also had), so the plan row's button never appeared. The three greens were run again, all passing, and are the ones below.
