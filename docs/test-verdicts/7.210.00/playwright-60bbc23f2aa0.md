---
item: 7.210.00
test: voc-datalake/frontend/e2e/tests/knowledge-refresh-marks.spec.ts::the knowledge review: what a refresh kept and dropped > a kept document names the version and commit it came from, and a citation gone
digest: 38655a3ac90f38cc717d0f605f41d797b5c4fcce1f5bc7da8a2c46bf5b54b6ba
verdict: ACCEPT
evaluator: voc-eval/111
author: voc-mp-b/author
sha: c86d8cde6
tree: 881b447345982b26a0e5c8eb368eef79cfa831fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

On the knowledge review an approver reads, a refresh's draft shows a kept document (Test strategy) with "Kept from version 1 (built from commit …)" and its gone citation marked "(not found at this refresh's commit)", and the switcher's segment for the shown document is the one pressed.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/knowledge-refresh-marks.spec.ts -g '(^| )the knowledge review: what a refresh kept and dropped a kept document names the version and commit it came from, and a citation gone$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend/src`, `public` and mock files were made equal to
the carry's staged tree (the `tree` above). Recorded at c86d8cde6, the carry's base. The spec pins that the review screen shows the marks the mock's fixed documents carry (its SCOPE note), so the breaks are in the web app's review, with the brief's exact commands:
- the mock API: `PORT=3418 node mock-server.js`, a fresh one for each run;
- the app: `VITE_ENABLE_WORKSPACE_DELETE=true VITE_ENABLE_ENGINEERING=true VITE_API_ENDPOINT=http://localhost:3418 npx vite --port 5418 --strictPort --host 127.0.0.1`;
- the tests: `E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<tmp>` and the brief's
  spec and the test's title as `-g`, from the author's `e2e` folder.

The author's tree was not edited. The servers were stopped afterwards.

## Break

The document switcher always presses its first segment (Architecture), whatever document is shown.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
@@ -39,7 +39,7 @@
   const id = useId()
   return (
     <>
-      <PressedChoices label={t('knowledge.kinds.label')} choices={KNOWLEDGE_KINDS} value={kind} onChange={onChange}
+      <PressedChoices label={t('knowledge.kinds.label')} choices={KNOWLEDGE_KINDS} value={KNOWLEDGE_KINDS[0]} onChange={onChange}
         display={(choice) => t(`knowledge.kinds.${choice}`)} className="tabs-track hidden w-fit flex-wrap sm:flex"
         pressedClassName="tab tab-active" idleClassName="tab" />
       <div className="sm:hidden">
```

## Red

```
  ✘  1 [admin] › tests/knowledge-refresh-marks.spec.ts:49:3 › the knowledge review: what a refresh kept and dropped › a kept document names the version and commit it came from, and a citation gone (18.5s)
    Error: <step>: <tmp>/screens/<shot>.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toHaveAttribute() failed",
    + ]
  1 failed
```

The step's own `toHaveAttribute` failed, and the step reported it.

## Green

Restored from a byte copy (compared equal to the author's file; vite reloaded it), then three runs, each on a fresh
mock:

```
  ✓  1 [admin] › tests/knowledge-refresh-marks.spec.ts:49:3 › the knowledge review: what a refresh kept and dropped › a kept document names the version and commit it came from, and a citation gone (4.0s)
  1 passed (4.4s)
```

```
  ✓  1 [admin] › tests/knowledge-refresh-marks.spec.ts:49:3 › the knowledge review: what a refresh kept and dropped › a kept document names the version and commit it came from, and a citation gone (3.5s)
  1 passed (3.9s)
```

```
  ✓  1 [admin] › tests/knowledge-refresh-marks.spec.ts:49:3 › the knowledge review: what a refresh kept and dropped › a kept document names the version and commit it came from, and a citation gone (3.2s)
  1 passed (3.6s)
```

## Reasons

- **tests_item**: it opens the repository's v2 draft, shows Test strategy, and checks the kept line, that Test strategy's segment and only it is pressed, and the stale citation's mark.
- **real_path**: the real built web app in a browser against the dev mock API (the mock being the gate's e2e edge for the knowledge routes, its documents fixed).
- **fails_on_break**: with the first segment always pressed, Test strategy's is not, so the step's own `toHaveAttribute('aria-pressed', 'true')` fails.
- **not_tautology**: the labels, versions and texts are the spec's literals and the mock's seeded data.
- **stable_3x**: three green runs, 1 passed each, with no retry. The waits are Playwright's own locator assertions
  and the suite's settle helper.
- **runs_in_gate**: a test in the mock run's spec list (e2e/lib/env.ts MOCK_SPEC_NAMES), named exactly by `-g`; its
  skips (not the mock, not the admin) did not fire.**Judged** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6), the first record of this test here, on the break voc-eval/85 judged it on.
