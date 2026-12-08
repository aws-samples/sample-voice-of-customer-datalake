---
item: 7.455.00
test: voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts::feedback boards in a workspace > a workspace's board is its own; the deployment's list does not show it
digest: 5f030e8f80773662fcf735e60549b3f6887171888b17000d79f1254518c16457
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The boards' and requests' routes act in the request's workspace: a workspace's board is its own, and a workspace cannot yet file a request or a +1 there, which the board says.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/boards-workspace.spec.ts -g '(^| )feedback boards in a workspace a workspace'"'"'s board is its own; the deployment'"'"'s list does not show it$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend` and `scripts` were made equal to train 28's frozen tip (the `tree` above), with its staged landing fix (tree b769940a) overlaid, through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), narrowed by `-g`, `--retries=0`, one worker. The author's tree was not edited; the servers were stopped after each run.

## Break

A workspace's board offers New request again, though the server refuses it there.

```diff
diff --git a/voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.tsx b/voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.tsx
--- a/voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.tsx
+++ b/voc-datalake/frontend/src/pages/FeatureRequests/FeatureBoard.tsx
@@ -79,7 +79,7 @@
       {!paused && inWorkspace ? <FilingClosedNotice /> : null}
       <div className="flex flex-wrap items-center justify-between gap-3">
         <p className="text-sm text-muted">{t('list.intro')}</p>
-        {paused || inWorkspace ? null : (
+        {paused ? null : (
           <button type="button" className="btn btn-primary" onClick={onNew}>
             <Plus size={16} aria-hidden="true" />{t('new.open')}
           </button>
```

## Red

```
[1/1] [admin] › tests/boards-workspace.spec.ts:75:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1) [admin] › tests/boards-workspace.spec.ts:75:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
    expect(received).toEqual(expected) // deep equality
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toHaveCount(expected) failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/boards-workspace.spec.ts:75:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
```

The spec's own assertion failed (the step's `toHaveCount` on New request), shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/boards-workspace.spec.ts:75:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (10.8s)
```

```
[1/1] [admin] › tests/boards-workspace.spec.ts:75:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (12.2s)
```

```
[1/1] [admin] › tests/boards-workspace.spec.ts:75:3 › feedback boards in a workspace › a workspace's board is its own; the deployment's list does not show it
  1 passed (10.8s)
```

## Reasons

- **tests_item**: the spec makes a board in a workspace and opens it there: the board is its own, it offers no New request and says why, and the deployment's board list does not show it.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, driven
  through the page; what it asserts is the app's own (its dialogs, its requests, its notices).
- **fails_on_break**: with the break above the spec fails at its own step's `toHaveCount` (New request is offered).
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; what was saved is read
  back from the mock.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list (e2e/lib/mock-specs.ts), named by `-g`, run alone on its own fresh
  mock; its skips (not the mock, not the admin) did not fire.
- **Judged** by voc-eval/248 on voc-lead's train 28 as 7.455.00 (at f8fa1920e, tree fd6b0120; staged tree b769940a), taken
  with voc-eval3's agreement: the Break, Red and Green above are this run's.
