---
item: 7.309.00
test: voc-datalake/frontend/e2e/tests/workspace-first-run.spec.ts::the first run: anyone else, in no workspace > a member of no workspace is told to ask for an invitation, and no page opens
digest: e49e7d1a161fe28e2d729d1d03de1142c6d9cbe0be8e164c11c5847a5d2417b4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-S12a-2b, the web app's side of a deployment born on workspaces: with the projects' switch on the web app knows it, opens nothing outside a workspace, and gives a caller with none a first run (a pl…

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-first-run.spec.ts -g '(^| )the first run: anyone else, in no workspace a member of no workspace is told to ask for an invitation, and no page opens$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

A member of no workspace who is no platform admin gets the platform admin's first run (the list and the create) instead of "You don't belong to a workspace yet".

```diff
diff --git a/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx b/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx
--- a/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx
+++ b/voc-datalake/frontend/src/workspace/WorkspaceChoice.tsx
@@ -161,7 +161,7 @@
 export function FirstWorkspace() {
   const { t } = useTranslation()
   const creates = useSeesPlatformConsole()
-  if (!creates) {
+  if (false) { // voc-eval break
     return <GatePage title={t('workspaces.noWorkspace.title')} body={t('workspaces.noWorkspace.body')} />
   }
   return <PlatformFirstRun />
```

## Red

```
[1/1] [admin] › tests/workspace-first-run.spec.ts:265:3 › the first run: anyone else, in no workspace › a member of no workspace is told to ask for an invitation, and no page opens
  1) [admin] › tests/workspace-first-run.spec.ts:265:3 › the first run: anyone else, in no workspace › a member of no workspace is told to ask for an invitation, and no page opens
    Error: workspace-first-run-03-no-workspace: <out>/red/screens/admin-dark-workspace-first-run-03-no-workspace.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: /projects: the no-workspace page, not the app",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/workspace-first-run.spec.ts:265:3 › the first run: anyone else, in no workspace › a member of no workspace is told to ask for an invitation, and no page opens
```

## Green

After `WorkspaceChoice.tsx` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/workspace-first-run.spec.ts:265:3 › the first run: anyone else, in no workspace › a member of no workspace is told to ask for an invitation, and no page opens
  1 passed (3.8s)
```

```
[1/1] [admin] › tests/workspace-first-run.spec.ts:265:3 › the first run: anyone else, in no workspace › a member of no workspace is told to ask for an invitation, and no page opens
  1 passed (3.7s)
```

```
[1/1] [admin] › tests/workspace-first-run.spec.ts:265:3 › the first run: anyone else, in no workspace › a member of no workspace is told to ask for an invitation, and no page opens
  1 passed (3.6s)
```

## Reasons

- **Tests the item.** A member of no workspace is told to ask for an invitation, and no page opens.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a member of no workspace who is no platform admin gets the platform admin's first run (the list and the create) instead of "You don't belong to a workspace yet"), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.309.00's e2e layer (voc-lead's 20:52: the four mock cases that stayed unrecorded while its owner gap held) at 2038bc33e with 7.615.00 in the tree, through scripts/mock-e2e.sh's two passes, on the dev mock born on workspaces (mock-workspaces.js).
