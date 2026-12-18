---
item: 7.614.00
test: voc-datalake/frontend/e2e/tests/workspace-says-what-holds.spec.ts::a workspace says what the server holds (7.614.00) > with the projects' switch on, the shared-data note names no projects @switched
digest: e7cb97fc7ab1d60ccd888dc76e7f6abe7f21912ed811276a4b64096edad1b85a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 83d086ada
tree: 6606b8aae2d6969e3ff57d543d529769d4f6592e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-says-what-holds.spec.ts -g '(^| )a workspace says what the server holds \(7\.614\.00\) with the projects'"'"' switch on, the shared-data note names no projects @switched$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

The notice names the projects as shared after the split.

```diff
diff --git a/voc-datalake/frontend/src/workspace/DeploymentDataNotice.tsx b/voc-datalake/frontend/src/workspace/DeploymentDataNotice.tsx
--- a/voc-datalake/frontend/src/workspace/DeploymentDataNotice.tsx
+++ b/voc-datalake/frontend/src/workspace/DeploymentDataNotice.tsx
@@ -36,7 +36,7 @@
       tone="warn"
       role="note"
       icon={Info}
-      text={split
+      text={false  // voc-eval break
         ? t('workspaces.deploymentSharedNoProjects', { name: workspace.name })
         : t('workspaces.deploymentShared', { name: workspace.name })}
     />
```

## Red

```
[1/1] [admin] › tests/workspace-says-what-holds.spec.ts:64:3 › a workspace says what the server holds (7.614.00) › with the projects' switch on, the shared-data note names no projects @switched
  1) [admin] › tests/workspace-says-what-holds.spec.ts:64:3 › a workspace says what the server holds (7.614.00) › with the projects' switch on, the shared-data note names no projects @switched
    Error: expect(locator).toHaveText(expected) failed
      - Expect "toHaveText" getByRole('note').filter({ hasText: /shared across the deployment until workspaces are switched on/ }) with timeout 15000ms
      - waiting for getByRole('note').filter({ hasText: /shared across the deployment until workspaces are switched on/ })
           - unexpected value "Projects, people, agents, company settings and the home brief are shared across the deployment until workspaces are switched on: what you see and create here does not belong to Acme Outfitters alone."
      67 |     await page.goto(site('/workspace/acme/company'), { waitUntil: 'domcontentloaded' })
      68 |     const note = page.getByRole('note').filter({ hasText: SHARED_NOTE })
    > 69 |     await expect(note).toHaveText(NO_PROJECTS)
      70 |     await expect(note).not.toContainText(/projects/i)
      71 |   })
      72 |
  1 failed
    [admin] › tests/workspace-says-what-holds.spec.ts:64:3 › a workspace says what the server holds (7.614.00) › with the projects' switch on, the shared-data note names no projects @switched
```

## Green

After `DeploymentDataNotice.tsx` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/workspace-says-what-holds.spec.ts:64:3 › a workspace says what the server holds (7.614.00) › with the projects' switch on, the shared-data note names no projects @switched
  1 passed (3.3s)
```

```
[1/1] [admin] › tests/workspace-says-what-holds.spec.ts:64:3 › a workspace says what the server holds (7.614.00) › with the projects' switch on, the shared-data note names no projects @switched
  1 passed (3.1s)
```

```
[1/1] [admin] › tests/workspace-says-what-holds.spec.ts:64:3 › a workspace says what the server holds (7.614.00) › with the projects' switch on, the shared-data note names no projects @switched
  1 passed (3.6s)
```

## Reasons

- **Tests the item.** With the projects' switch on, the shared-data note names no projects @switched.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the notice names the projects as shared after the split), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's e2e (voc-mp-d's 3a7aede7a, pre-judged GO at 06:27) at 83d086ada. The break is the one this test was pre-judged on, through scripts/mock-e2e.sh's two passes.
