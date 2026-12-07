---
item: 7.414.00
test: voc-datalake/frontend/e2e/tests/library.spec.ts::library > the page offers its project filter outside a workspace and none inside acme
digest: 038dbacf8424b8662d95bc658970523ae62decaae6fc3b914a2e23eb62df81ec
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Library page and an interview's Save to Library follow the projects' switch, and Save to Library no longer fails inside a workspace.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/library.spec.ts -g '(^| )library the page offers its project filter outside a workspace and none inside acme$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to train 18's frozen tip (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test, `--retries=0`, one worker, from the scratch tree's `e2e` folder. The author's tree was not
edited; the servers were stopped after each run.

## Break

Projects can be linked everywhere, so the Library page offers its project filter inside a workspace before the switch too.

```diff
diff --git a/voc-datalake/frontend/src/workspace/projectLinks.ts b/voc-datalake/frontend/src/workspace/projectLinks.ts
--- a/voc-datalake/frontend/src/workspace/projectLinks.ts
+++ b/voc-datalake/frontend/src/workspace/projectLinks.ts
@@ -18,7 +18,7 @@
 export const LINK_NOT_IN_A_WORKSPACE = 'Linking a library item to a project is not available in a workspace yet.'
 /** Whether projects can be linked: inside a workspace once projects are per workspace, outside one before. */
 export function projectsLinkable(inWorkspace: boolean, perWorkspace: boolean): boolean {
-  return perWorkspace ? inWorkspace : !inWorkspace
+  return true
 }
 
 /**
```

## Red

```
[1/1] [admin] › tests/library.spec.ts:84:3 › library › the page offers its project filter outside a workspace and none inside acme
  1) [admin] › tests/library.spec.ts:84:3 › library › the page offers its project filter outside a workspace and none inside acme
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: expect(locator).toHaveCount(expected) failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/library.spec.ts:84:3 › library › the page offers its project filter outside a workspace and none inside acme
  1 passed (3.4s)
```

```
[1/1] [admin] › tests/library.spec.ts:84:3 › library › the page offers its project filter outside a workspace and none inside acme
  1 passed (3.4s)
```

```
[1/1] [admin] › tests/library.spec.ts:84:3 › library › the page offers its project filter outside a workspace and none inside acme
  1 passed (3.4s)
```

## Reasons

- **tests_item**: the spec opens the Library page outside a workspace and inside acme, before the projects' switch, and
  reads whether the page offers its project filter there.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's workspaces; the page's filter is
  the app's own (workspace/projectLinks.ts), entered through its route.
- **fails_on_break**: with the break above, the spec fails at its own assertion (the filter offered inside acme).
- **not_tautology**: the workspace, its slug and the page's labels are the spec's literals and the mock's seed.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.414.00 (at a2c912d05, tree 2886c353), judged GO earlier at voc-mp-g's
  cc0372406 (working 7.400.00): the Break, Red and Green above are this run's. The spec's other two cases call the dev
  mock's API alone, so no product break reaches them; they are not recorded.
