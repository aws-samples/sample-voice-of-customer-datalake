---
item: 7.414.00
test: voc-datalake/frontend/e2e/tests/library.spec.ts::library > after the switch, acme links an item to its own project only, and outside a workspace none is offered
digest: 746487173753f42e9e41cd0b429cc72ab6adc04dc91e40c74c561821468b7493
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: b57e61415
tree: d32dd7fca3a9db8628e3c4961efa4e7426de4996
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/library.spec.ts -g '(^| )library after the switch, acme links an item to its own project only, and outside a workspace none is offered$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to train 21's frozen tip (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), this test in its second pass (the `@switched` tests, on a Vite built with `VITE_PROJECTS_PER_WORKSPACE=true`), the first pass a no-op,
narrowed by `-g` to it, `--retries=0`, one worker, from the scratch tree's `e2e` folder. The author's tree was not
edited; the servers were stopped after each run.

## Break

Projects are linked outside a workspace only, whatever the projects' switch says, so after the switch acme's item editor offers no project.

```diff
diff --git a/voc-datalake/frontend/src/workspace/projectLinks.ts b/voc-datalake/frontend/src/workspace/projectLinks.ts
--- a/voc-datalake/frontend/src/workspace/projectLinks.ts
+++ b/voc-datalake/frontend/src/workspace/projectLinks.ts
@@ -18,7 +18,7 @@
 export const LINK_NOT_IN_A_WORKSPACE = 'Linking a library item to a project is not available in a workspace yet.'
 /** Whether projects can be linked: inside a workspace once projects are per workspace, outside one before. */
 export function projectsLinkable(inWorkspace: boolean, perWorkspace: boolean): boolean {
-  return perWorkspace ? inWorkspace : !inWorkspace
+  return !inWorkspace
 }
 
 /**
```

## Red

```
[1/1] [admin] › tests/library.spec.ts:97:3 › library › after the switch, acme links an item to its own project only, and outside a workspace none is offered @switched
  1) [admin] › tests/library.spec.ts:97:3 › library › after the switch, acme links an item to its own project only, and outside a workspace none is offered @switched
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
```

The spec's own assertion failed, shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/library.spec.ts:97:3 › library › after the switch, acme links an item to its own project only, and outside a workspace none is offered @switched
  1 passed (7.7s)
```

```
[1/1] [admin] › tests/library.spec.ts:97:3 › library › after the switch, acme links an item to its own project only, and outside a workspace none is offered @switched
  1 passed (7.6s)
```

```
[1/1] [admin] › tests/library.spec.ts:97:3 › library › after the switch, acme links an item to its own project only, and outside a workspace none is offered @switched
  1 passed (7.6s)
```

## Reasons

- **tests_item**: the spec turns the mock's switch on and edits the seeded item in acme: the editor offers 'No project' and acme's own project only, the link saves and is read back, and outside a workspace no project is offered.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's workspaces, driven through the
  page: the Library page, its filter and its item editor are the app's own (workspace/projectLinks.ts decides where a
  project can be linked).
- **fails_on_break**: with the break above, the spec fails at its own assertion (no project field in acme's editor after the switch).
- **not_tautology**: the workspace, its project, the item and the page's labels are the spec's literals and the mock's
  seed; what was saved is read back from the mock.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
- **Judged** by voc-eval/248 on voc-lead's train 21 as 7.414.00 (at b57e61415, tree d32dd7fc): the Break, Red and Green above are
  this run's.
