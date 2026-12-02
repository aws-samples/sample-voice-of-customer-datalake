---
item: 7.221.00
test: voc-datalake/frontend/e2e/tests/wizard-start-error.spec.ts::the PRD / PR-FAQ wizard on a refused start > names the refused type with its reason, stays open, and retries only that type
digest: c920916aedb0012506c7584fe63588adee39f9b300fd7b27faaae22cfeae5884
verdict: ACCEPT
evaluator: voc-eval/128
author: voc-mp-e/author
sha: 4e42b3a02
tree: e7890ed2f2f1abe6c8a0d3ad93b1bff75cd94806
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A refused PRD start beside a started PR/FAQ is named in the wizard with the server's reason, the PR/FAQ said to be running, and the wizard stays open; Generate again asks for the PRD only, and the wizard closes.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/wizard-start-error.spec.ts -g '(^| )the PRD \/ PR-FAQ wizard on a refused start names the refused type with its reason, stays open, and retries only that type$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend/src`, `public` and mock files were made equal to
the carry's staged tree (the `tree` above). Recorded at 4e42b3a02, the carry's base. The spec drives the web app's PRD / PR-FAQ wizard against the dev mock, the PRD's start answered 400 by the spec's own page.route, so the break is in the web app's retry, with the brief's exact commands:
- the mock API: `PORT=3418 node mock-server.js`, a fresh one for each run;
- the app: `VITE_ENABLE_WORKSPACE_DELETE=true VITE_ENABLE_ENGINEERING=true VITE_API_ENDPOINT=http://localhost:3418 npx vite --port 5418 --strictPort --host 127.0.0.1`;
- the tests: `E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<tmp>` and the brief's
  spec and the test's title as `-g`, from the author's `e2e` folder.

The author's tree was not edited. The servers were stopped afterwards.

## Break

Generate again starts with nothing marked started (the last refusal's started types not passed).

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx
@@ -288,7 +288,7 @@
         }}
         onSubmitDoc={() => {
           // A retry asks only for the types the last attempt did not start (docStarts.ts).
-          wizard.setGenerating('doc'); docMut.mutate(startedSoFar(docMut.error))
+          wizard.setGenerating('doc'); docMut.mutate()
         }}
         onSubmitMerge={() => {
           wizard.setGenerating('merge'); mergeMut.mutate()
```

## Red

```
  ✘  1 [admin] › tests/wizard-start-error.spec.ts:72:3 › the PRD / PR-FAQ wizard on a refused start › names the refused type with its reason, stays open, and retries only that type (5.7s)
    Error: <step>: <tmp>/screens/<shot>.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toStrictEqual() failed",
    + ]
  1 failed
```

The step's own `toStrictEqual` failed, and the step reported it.

## Green

Restored from a byte copy (compared equal to the author's file; vite reloaded it), then three runs, each on a fresh
mock:

```
  ✓  1 [admin] › tests/wizard-start-error.spec.ts:72:3 › the PRD / PR-FAQ wizard on a refused start › names the refused type with its reason, stays open, and retries only that type (4.9s)
  1 passed (5.4s)
```

```
  ✓  1 [admin] › tests/wizard-start-error.spec.ts:72:3 › the PRD / PR-FAQ wizard on a refused start › names the refused type with its reason, stays open, and retries only that type (5.0s)
  1 passed (5.6s)
```

```
  ✓  1 [admin] › tests/wizard-start-error.spec.ts:72:3 › the PRD / PR-FAQ wizard on a refused start › names the refused type with its reason, stays open, and retries only that type (4.7s)
  1 passed (5.1s)
```

## Reasons

- **tests_item**: it ticks both types, has the PRD's start refused with a reason (the spec's page.route) while the mock starts the PR/FAQ, checks the dialog's refusal and running lines and that it stays open, then clicks Generate again and checks the starts sent were PRD and PR/FAQ, then the PRD alone
- **real_path**: the real built web app in a browser against the dev mock, only the PRD's start answered by the spec
- **fails_on_break**: with nothing marked started, the retry asks for the PR/FAQ again, and the starts sent differ
- **not_tautology**: the labels, versions and texts are the spec's literals and the mock's seeded data.
- **stable_3x**: three green runs, 1 passed each, with no retry. The waits are Playwright's own locator assertions
  and the suite's settle helper.
- **runs_in_gate**: a test in the mock run's spec list (e2e/lib/env.ts MOCK_SPEC_NAMES), named exactly by `-g`; its
  skips (not the mock, not the admin) did not fire.The same break is the page test's (ProjectDetail.docStart.test.tsx) in 7.221.00's vitest records.
