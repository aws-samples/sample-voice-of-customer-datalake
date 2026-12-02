---
item: 7.210.00
test: voc-datalake/frontend/e2e/tests/knowledge-refresh-marks.spec.ts::the knowledge review: what a refresh kept and dropped > a document learned again shows what it dropped
digest: 2e12d8e4c289e96e5e6fc180b830da1b310af2381b23f4957e5fadd089b6ec35
verdict: ACCEPT
evaluator: voc-eval/123
author: voc-mp-b/author
sha: e60e59184
tree: 862d772b2e71e1125d6e6933e3c0e0643428151d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---
## Item

On the knowledge review, a document the refresh learned again (Conventions) shows its "Dropped since version 1: not found again by this refresh" section with v1's claim, and none of its citations is marked.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/knowledge-refresh-marks.spec.ts -g '(^| )the knowledge review: what a refresh kept and dropped a document learned again shows what it dropped$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend/src`, `public` and mock files were made equal to
the carry's staged tree (the `tree` above). Recorded at c86d8cde6, the carry's base. The spec pins that the review screen shows the marks the mock's fixed documents carry (its SCOPE note), so the breaks are in the web app's review, with the brief's exact commands:
- the mock API: `PORT=3418 node mock-server.js`, a fresh one for each run;
- the app: `VITE_ENABLE_WORKSPACE_DELETE=true VITE_ENABLE_ENGINEERING=true VITE_API_ENDPOINT=http://localhost:3418 npx vite --port 5418 --strictPort --host 127.0.0.1`;
- the tests: `E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<tmp>` and the brief's
  spec and the test's title as `-g`, from the author's `e2e` folder.

The author's tree was not edited. The servers were stopped afterwards.

## Break

The document switcher's choice is ignored (its `onChange` does nothing), so the review keeps showing its first document.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
@@ -39,7 +39,7 @@
   const id = useId()
   return (
     <>
-      <PressedChoices label={t('knowledge.kinds.label')} choices={KNOWLEDGE_KINDS} value={kind} onChange={onChange}
+      <PressedChoices label={t('knowledge.kinds.label')} choices={KNOWLEDGE_KINDS} value={kind} onChange={() => {}}
         display={(choice) => t(`knowledge.kinds.${choice}`)} className="tabs-track hidden w-fit flex-wrap sm:flex"
         pressedClassName="tab tab-active" idleClassName="tab" />
       <div className="sm:hidden">
```

## Red

```
  ✘  1 [admin] › tests/knowledge-refresh-marks.spec.ts:69:3 › the knowledge review: what a refresh kept and dropped › a document learned again shows what it dropped (19.7s)
    Error: <step>: <tmp>/screens/<shot>.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toBeVisible() failed",
    + ]
  1 failed
```

The step's own `toBeVisible` failed, and the step reported it.

## Green

Restored from a byte copy (compared equal to the author's file; vite reloaded it), then three runs, each on a fresh
mock:

```
  ✓  1 [admin] › tests/knowledge-refresh-marks.spec.ts:69:3 › the knowledge review: what a refresh kept and dropped › a document learned again shows what it dropped (3.3s)
  1 passed (3.8s)
```

```
  ✓  1 [admin] › tests/knowledge-refresh-marks.spec.ts:69:3 › the knowledge review: what a refresh kept and dropped › a document learned again shows what it dropped (5.0s)
  1 passed (5.6s)
```

```
  ✓  1 [admin] › tests/knowledge-refresh-marks.spec.ts:69:3 › the knowledge review: what a refresh kept and dropped › a document learned again shows what it dropped (3.9s)
  1 passed (4.5s)
```

## Reasons

- **tests_item**: it opens the draft, shows Conventions, and checks the Dropped section's heading, the dropped claim, and that no citation is marked there.
- **real_path**: the real built web app in a browser against the dev mock API.
- **fails_on_break**: with the choice ignored, Conventions is never shown, so the step's own `toBeVisible` on the Dropped heading fails.
- **not_tautology**: the labels, versions and texts are the spec's literals and the mock's seeded data.
- **stable_3x**: three green runs, 1 passed each, with no retry. The waits are Playwright's own locator assertions
  and the suite's settle helper.
- **runs_in_gate**: a test in the mock run's spec list (e2e/lib/env.ts MOCK_SPEC_NAMES), named exactly by `-g`; its
  skips (not the mock, not the admin) did not fire.**Judged** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6), the first record of this test here, on the break voc-eval/85 judged it on.
- **Judged again** by voc-eval/113 on voc-lead's carry of 7.177.00 as 7.212.00 (env.ts's MOCK_SPEC_NAMES gains knowledge-reject; tree bf2cfac6, at 560b1667f; the spec or a file it imports moved, so its digest did): the same break, red at toBeVisible (18.7s), then green 3/3 (4.2 s, 4.4 s, 3.5 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at toBeVisible (19.4s), then green 3/3 (5.3s, 4.9s, 4.9s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
