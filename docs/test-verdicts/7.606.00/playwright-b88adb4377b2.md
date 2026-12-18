---
item: 7.606.00
test: voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts::the erasure panels once moved into default > an email is the deployment's, an author acme's
digest: e27d53563323c494d94302a220f8a68fe340bdd728e141badeec9f4fdb67b964
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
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

The route split's (e4) follow-up (TENETS D5): once the deployment has moved into default, Administration's "Delete all data from a source" still sent the erasure as the deployment's, which the server…

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts -g '(^| )the erasure panels once moved into default an email is the deployment'"'"'s, an author acme'"'"'s$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

The 'Deployment-wide erasures by email' list reads the current workspace's jobs (acme's) instead of the deployment's; the email is still sent without X-Workspace-Id.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
@@ -182,7 +182,7 @@
   useMoveReadOnFocus()
   const { data: jobs = [] } = useErasureJobs()
   // Once moved, the deployment-wide erasures by email are the deployment's jobs: read only then.
-  const { data: deploymentJobs = [] } = useErasureJobs('deployment', moved)
+  const { data: deploymentJobs = [] } = useErasureJobs('workspace', moved)  // voc-eval break
   const { sources, source, pick } = useWithinSource(profiles)
   const needsSource = SOURCE_SCOPED_FIELDS.has(field) && source === ''
   const hintId = useId()
```

## Red

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:102:3 › the erasure panels once moved into default › an email is the deployment's, an author acme's
  1) [admin] › tests/erasure-panels-moved.spec.ts:102:3 › the erasure panels once moved into default › an email is the deployment's, an author acme's
    Error: erasure-panels-moved-02-person: <out>/red/screens/admin-dark-erasure-panels-moved-02-person.png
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
  1 failed
    [admin] › tests/erasure-panels-moved.spec.ts:102:3 › the erasure panels once moved into default › an email is the deployment's, an author acme's
```

## Green

After `ErasurePanel.tsx` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:102:3 › the erasure panels once moved into default › an email is the deployment's, an author acme's
  1 passed (5.0s)
```

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:102:3 › the erasure panels once moved into default › an email is the deployment's, an author acme's
  1 passed (5.0s)
```

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:102:3 › the erasure panels once moved into default › an email is the deployment's, an author acme's
  1 passed (5.1s)
```

## Reasons

- **Tests the item.** An email is the deployment's, an author acme's.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the 'Deployment-wide erasures by email' list reads the current workspace's jobs (acme's) instead of the deployment's; the email is still sent without X-Workspace-Id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
