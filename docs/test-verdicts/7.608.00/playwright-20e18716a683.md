---
item: 7.608.00
test: voc-datalake/frontend/e2e/tests/workflow-plan-check.spec.ts::the workflow editor: a plan check is drawn as a gate > the feature flow's plan check: a gate with its glyph and label (en)
digest: dc8f41c942d43128a17ed8041f49a01429ac36083ec49cff7e0fc5ddc361f487
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workflow-plan-check.spec.ts -g '(^| )the workflow editor: a plan check is drawn as a gate the feature flow'"'"'s plan check: a gate with its glyph and label \(en\)$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

NodeKinds.ts draws plan_check as a platform step, not a gate.

```diff
diff --git a/voc-datalake/frontend/src/components/WorkflowEditor/nodes/nodeKinds.ts b/voc-datalake/frontend/src/components/WorkflowEditor/nodes/nodeKinds.ts
--- a/voc-datalake/frontend/src/components/WorkflowEditor/nodes/nodeKinds.ts
+++ b/voc-datalake/frontend/src/components/WorkflowEditor/nodes/nodeKinds.ts
@@ -38,7 +38,7 @@
   persona_review: 'gate',
   final_review: 'gate',
   quality_gate: 'gate',
-  plan_check: 'gate',
+  plan_check: 'platform',  // voc-eval break
   agent: 'agent',
   // (Learn and the coach: a model runs them)
   learning_loop: 'agent',
```

## Red

```
[1/1] [admin] › tests/workflow-plan-check.spec.ts:35:3 › the workflow editor: a plan check is drawn as a gate › the feature flow's plan check: a gate with its glyph and label (en)
  1) [admin] › tests/workflow-plan-check.spec.ts:35:3 › the workflow editor: a plan check is drawn as a gate › the feature flow's plan check: a gate with its glyph and label (en)
    Error: workflow-plan-check-01-en: <out>/red/screens/admin-dark-workflow-plan-check-01-en.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toHaveAttribute(expected) failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/workflow-plan-check.spec.ts:35:3 › the workflow editor: a plan check is drawn as a gate › the feature flow's plan check: a gate with its glyph and label (en)
```

## Green

After `nodeKinds.ts` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/workflow-plan-check.spec.ts:35:3 › the workflow editor: a plan check is drawn as a gate › the feature flow's plan check: a gate with its glyph and label (en)
  1 passed (3.7s)
```

```
[1/1] [admin] › tests/workflow-plan-check.spec.ts:35:3 › the workflow editor: a plan check is drawn as a gate › the feature flow's plan check: a gate with its glyph and label (en)
  1 passed (3.7s)
```

```
[1/1] [admin] › tests/workflow-plan-check.spec.ts:35:3 › the workflow editor: a plan check is drawn as a gate › the feature flow's plan check: a gate with its glyph and label (en)
  1 passed (3.7s)
```

## Reasons

- **Tests the item.** The feature flow's plan check: a gate with its glyph and label (en).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (nodeKinds.ts draws plan_check as a platform step, not a gate), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry in voc-mp-work at f2bcc5d58 (7.608.00, voc-mp-e's plan-check e2e with its literal titles, unstaged). Pre-judged GO on both breaks for both locales; this case is recorded on one of them.
