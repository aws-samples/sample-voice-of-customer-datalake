---
item: 7.268.00
test: voc-datalake/frontend/e2e/tests/connect-pin-workspace.spec.ts::connect: a token pinned inside a workspace > a project of the workspace is listed and pins the token
digest: a82865fe9410a5a3620eb19f157d4d267cd8ec4dd8ced4845b422cd86fe56475
verdict: ACCEPT
evaluator: voc-eval/182
author: voc-mp-d/author
sha: e9a8a54db
tree: 468f3c614cf8de25b1dfaae4a31a1420768a5867
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Inside a workspace, the Connect page's token may pin only a project of that workspace (once the projects flip takes effect, which the spec models): the picker lists the workspace's own project and a token pinned to it is made; a deployment project from a link is refused by name with no token; a project that does not exist says not found, never elsewhere.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/connect-pin-workspace.spec.ts -g '(^| )connect: a token pinned inside a workspace a project of the workspace is listed and pins the token$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test, `--retries=0`, one worker, from the scratch tree's `e2e` folder. The spec switches the
mock's workspaces and its projects flip on before and off after. The author's tree was not edited; the servers were
stopped after each run.

## Break

The Connect page's project picker lists no project (the projects list read, none offered).

```diff
diff --git a/voc-datalake/frontend/src/pages/Connect/Connect.tsx b/voc-datalake/frontend/src/pages/Connect/Connect.tsx
--- a/voc-datalake/frontend/src/pages/Connect/Connect.tsx
+++ b/voc-datalake/frontend/src/pages/Connect/Connect.tsx
@@ -30,7 +30,7 @@
 function useProjectChoices(): readonly ProjectChoice[] {
   // The shared projects list entry (Projects page, pickers, breadcrumbs).
   const { data } = useQuery({ queryKey: projectsKey(), queryFn: () => projectsApi.getProjects() })
-  return useMemo(() => (data?.projects ?? []).map((p) => ({ project_id: p.project_id, name: p.name })), [data])
+  return useMemo(() => (data?.projects ?? []).filter(() => false).map((p) => ({ project_id: p.project_id, name: p.name })), [data])
 }
 
 function ConnectBody({ apiEndpoint }: Readonly<{ apiEndpoint: string }>) {
```

## Red

```
[1/1] [admin] › tests/connect-pin-workspace.spec.ts:65:3 › connect: a token pinned inside a workspace › a project of the workspace is listed and pins the token
  1) [admin] › tests/connect-pin-workspace.spec.ts:65:3 › connect: a token pinned inside a workspace › a project of the workspace is listed and pins the token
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
      118 | }
      119 |
```

The spec's own `toHaveCount(1)` on the picker's option for the workspace's project failed: none was listed.

## Green

Three runs on the staged tree (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/connect-pin-workspace.spec.ts:65:3 › connect: a token pinned inside a workspace › a project of the workspace is listed and pins the token
  1 passed (3.6s)
```

```
[1/1] [admin] › tests/connect-pin-workspace.spec.ts:65:3 › connect: a token pinned inside a workspace › a project of the workspace is listed and pins the token
  1 passed (3.6s)
```

```
[1/1] [admin] › tests/connect-pin-workspace.spec.ts:65:3 › connect: a token pinned inside a workspace › a project of the workspace is listed and pins the token
  1 passed (3.6s)
```

## Reasons

- **tests_item**: inside a workspace, its own project is listed (and no deployment project), and a token pinned to it is made: the one-time banner, no alert.
- **real_path**: the real app (Vite over the scratch frontend: the Connect page, its MintTokenForm and pinRefusal)
  against the dev mock, whose mint keeps the server's four pin outcomes (mock-connect.js, held to
  lambda/shared/test/fixtures/mcp-pin-outcomes.json by its own test); the workspace entered by its address.
- **fails_on_break**: with no project offered, the spec fails at its own count of the workspace's project in the picker.
- **not_tautology**: the refusal's words, the projects and the workspace are the spec's literals and the mock's seed.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
