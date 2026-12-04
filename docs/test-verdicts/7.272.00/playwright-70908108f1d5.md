---
item: 7.272.00
test: voc-datalake/frontend/e2e/tests/assistant-workspace-plan.spec.ts::the owner's request in a workspace that shares the deployment's data > outside a workspace it is one plan card
digest: 9cd586d22787a5e322c310594e34dc7b9cdef0aa37855bc8bf9eab9f0fe59f9f
verdict: ACCEPT
evaluator: voc-eval/189
author: voc-mp-e/author
sha: f1af504ab
tree: 81fb3334cc67c1ac99a4e506a9988c65fb9bf488
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace that still shares the deployment's data, the owner's build request is refused before its card in the server's sentence, which the stream says itself as a notice, and any later card holds no refused write; outside a workspace it is one plan card. On the dev mock this spec shows the page drawing both answers; the stream's refusal itself is pinned at unit level and by the item's live check.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/assistant-workspace-plan.spec.ts -g '(^| )the owner'"'"'s request in a workspace that shares the deployment'"'"'s data outside a workspace it is one plan card$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test, `--retries=0`, one worker, from the scratch tree's `e2e` folder. The author's tree was
not edited; the servers were stopped after each run.

## Break

The plan card is drawn hidden.

```diff
diff --git a/voc-datalake/frontend/src/assistant/approvals/previews/PlanCard.tsx b/voc-datalake/frontend/src/assistant/approvals/previews/PlanCard.tsx
--- a/voc-datalake/frontend/src/assistant/approvals/previews/PlanCard.tsx
+++ b/voc-datalake/frontend/src/assistant/approvals/previews/PlanCard.tsx
@@ -141,7 +141,7 @@
   const numbers = new Map(args.steps.map((step, index) => [step.id, index + 1]))
   const numberOf: StepNumberOf = (id) => numbers.get(id)
   return (
-    <div className="space-y-2" data-testid="plan-card">
+    <div className="space-y-2" data-testid="plan-card" hidden>
       <p className="text-[12px] font-medium text-muted">{t('preview.plan.goal')}</p>
       <p className="text-sm text-text-strong">{args.goal}</p>
       <PlanProblems plan={args} />
```

## Red

```
[1/1] [admin] › tests/assistant-workspace-plan.spec.ts:44:3 › the owner's request in a workspace that shares the deployment's data › outside a workspace it is one plan card
  1) [admin] › tests/assistant-workspace-plan.spec.ts:44:3 › the owner's request in a workspace that shares the deployment's data › outside a workspace it is one plan card
    Error: expect(locator).toBeVisible() failed
    Locator:  getByTestId('plan-card')
    Expected: visible
    Received: hidden
    Timeout:  15000ms
      - Expect "toBeVisible" getByTestId('plan-card') with timeout 15000ms
      - waiting for getByTestId('plan-card')
           - unexpected value "hidden"
      47 |     await openFloating(page)
      48 |     await ask(page, REQUEST)
    > 49 |     await expect(planCard(page)).toBeVisible()
      50 |     await expect(planCard(page)).toContainText('Create the project')
```

The spec's own `toBeVisible` on the plan card failed: the card was in the page but not shown.

## Green

Three runs on the staged tree (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/assistant-workspace-plan.spec.ts:44:3 › the owner's request in a workspace that shares the deployment's data › outside a workspace it is one plan card
  1 passed (6.1s)
```

```
[1/1] [admin] › tests/assistant-workspace-plan.spec.ts:44:3 › the owner's request in a workspace that shares the deployment's data › outside a workspace it is one plan card
  1 passed (5.2s)
```

```
[1/1] [admin] › tests/assistant-workspace-plan.spec.ts:44:3 › the owner's request in a workspace that shares the deployment's data › outside a workspace it is one plan card
  1 passed (4.8s)
```

## Reasons

- **tests_item**: outside any workspace the owner's request (import reviews, make a project) is one plan card holding the project's create, and the shared sentence is not said. This is the page's half only: the answer is the dev mock's scripted assistant
  (mock-assistant-plans.js, from the mock's own copy of the server's rule), so none of the stream's refusal is on this
  path. That half is pinned at unit level (run.workspace-sharing.test.ts drives runAssistant end to end) and closed by
  the item's `e2e live-only` exemption's live check.
- **real_path**: the real app (Vite over the scratch frontend: the floating assistant, its conversation log and the
  plan card) against the dev mock's chat stream; the workspace entered through its picker.
- **fails_on_break**: with the card hidden, the spec fails at its own visibility check of the card.
- **not_tautology**: the request, the server's sentence and the card are the spec's literals and the mock's script.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
