---
item: 7.248.00
test: voc-datalake/frontend/e2e/tests/plan-choice.spec.ts::a choosing plan step > its result names the approved option it picked, its text as approved, and why
digest: 1cb812668ad6a190a14705eafd5876ca24b1e27ea6d638eae188513dac8ff22e
verdict: ACCEPT
evaluator: voc-eval/159
author: voc-lead-3h/b4wland
sha: 4f8698fd3
tree: 26a595a54ae8f026ae317fe7349738457559ce8b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan step can pick one of the options the user approved; the finished choosing step shows the person what it picked:
on /agents/runs, the plan's step result labels each part (Picked option, Feature idea, Why) over the option's id, its
approved text as written and the reason, and shows no other candidate's text. (The plan card's list of candidates is
pinned at the component layer, PlanChoiceCard.test.tsx: the dev mock's chat never proposes a plan, so no mock flow
reaches the card.)

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/plan-choice.spec.ts -g '(^| )a choosing plan step its result names the approved option it picked, its text as approved, and why$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test (`its result names the approved option`), `--project=admin`, `--retries=0`, one worker,
from the scratch tree's `e2e` folder. The mock seeds the choosing plan and stores its finished step as the conductor
does. The author's tree was not edited; the servers were stopped after each run.

## Break

A pick's result is shown unlabelled (StepResult's `labelled` off).

```diff
diff --git a/voc-datalake/frontend/src/assistant/planProgress/StepResult.tsx b/voc-datalake/frontend/src/assistant/planProgress/StepResult.tsx
--- a/voc-datalake/frontend/src/assistant/planProgress/StepResult.tsx
+++ b/voc-datalake/frontend/src/assistant/planProgress/StepResult.tsx
@@ -52,7 +52,7 @@
 export function StepResult({ outputs }: Readonly<{ outputs: Record<string, string> }>) {
   const { t } = useTranslation('assistantTools')
   const entries = Object.entries(outputs).filter(([, value]) => value.trim() !== '')
-  const labelled = 'choice' in outputs
+  const labelled = false
   if (entries.length === 0) {
     return <p className="text-[12px] italic text-muted" data-testid="plan-step-no-result">{t('preview.plan.result.none')}</p>
   }
```

## Red

```
[1/1] [admin] › tests/plan-choice.spec.ts:27:3 › a choosing plan step › its result names the approved option it picked, its text as approved, and why
  1) [admin] › tests/plan-choice.spec.ts:27:3 › a choosing plan step › its result names the approved option it picked, its text as approved, and why
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toHaveText(expected) failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/plan-choice.spec.ts:27:3 › a choosing plan step › its result names the approved option it picked, its text as approved, and why
```

The spec's own step failed at its assertion on the result's labels (`toHaveText` of Picked option, Feature idea, Why).

## Green

Three runs on the staged tree (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/plan-choice.spec.ts:27:3 › a choosing plan step › its result names the approved option it picked, its text as approved, and why
  1 passed (9.6s)
```

```
[1/1] [admin] › tests/plan-choice.spec.ts:27:3 › a choosing plan step › its result names the approved option it picked, its text as approved, and why
  1 passed (11.6s)
```

```
[1/1] [admin] › tests/plan-choice.spec.ts:27:3 › a choosing plan step › its result names the approved option it picked, its text as approved, and why
  1 passed (9.7s)
```

## Reasons

- **tests_item**: the finished choosing step's result names the option picked, its approved text and why, labelled,
  and no other candidate's text.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's plan routes, opened from
  /agents/runs as a person does.
- **fails_on_break**: with the labels off, the spec fails at its own label assertion.
- **not_tautology**: the labels, the option's id and texts and the reason are the spec's literals and the mock's seed.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list (MOCK_SPEC_NAMES), named by `-g`, run alone on its own fresh mock.
