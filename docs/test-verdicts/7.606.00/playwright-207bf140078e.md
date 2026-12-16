---
item: 7.606.00
test: voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts::the erasure panels once moved into default > a whole source is erased in default, from acme
digest: b5e9c9d47a31832936b1b9903c611befbf88664bab7184d92752149079880eab
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
sha: 83655e7cd
tree: 177d05f2612069a3c25e6179e7b70aaeb76dba69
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts -g '(^| )the erasure panels once moved into default a whole source is erased in default, from acme$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

The whole-source start names the current workspace (acme) instead of default; the picker and jobs are still read from default, so every step before the POST runs as before.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
@@ -138,7 +138,7 @@
   const scheduleOn = isScheduleOn(status, source)
   const started = jobs.find((job) => job.job_id === startedId)
   const start = useStartErasure(({ confirm, legalBasis }: { confirm: string; legalBasis: string }) =>
-    sourceProfilesApi.startSourceErasure({ source, confirm, legalBasis }, scope), {
+    sourceProfilesApi.startSourceErasure({ source, confirm, legalBasis }, 'workspace'), {  // voc-eval break
     onAccepted: (job) => {
       setConfirming(false)
       setStartedId(job?.job_id ?? null)
```

## Red

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:72:3 › the erasure panels once moved into default › a whole source is erased in default, from acme
  1) [admin] › tests/erasure-panels-moved.spec.ts:72:3 › the erasure panels once moved into default › a whole source is erased in default, from acme
    Error: erasure-panels-moved-01-whole-source: <out>/red/screens/admin-dark-erasure-panels-moved-01-whole-source.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: POST /settings/erasure: status, X-Workspace-Id",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/erasure-panels-moved.spec.ts:72:3 › the erasure panels once moved into default › a whole source is erased in default, from acme
```

## Green

After `SourceErasurePanel.tsx` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:72:3 › the erasure panels once moved into default › a whole source is erased in default, from acme
  1 passed (4.2s)
```

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:72:3 › the erasure panels once moved into default › a whole source is erased in default, from acme
  1 passed (4.2s)
```

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:72:3 › the erasure panels once moved into default › a whole source is erased in default, from acme
  1 passed (4.2s)
```

## Reasons

- **Tests the item.** A whole source is erased in default, from acme.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the whole-source start names the current workspace (acme) instead of default; the picker and jobs are still read from default, so every step before the POST runs as before), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
