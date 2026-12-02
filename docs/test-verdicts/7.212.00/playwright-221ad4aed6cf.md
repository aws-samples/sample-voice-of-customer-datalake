---
item: 7.212.00
test: voc-datalake/frontend/e2e/tests/knowledge-reject.spec.ts::the knowledge review: reject a version with a reason > Reject asks why before it sends anything
digest: 0e918f9179f55e9df301284e09dcba8430a809d5565dbcf24d59a8469d30c470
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

On the knowledge review, Reject on a draft asks why before it sends anything: with no reason it says "Say why in a few words." and marks the reason invalid.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/knowledge-reject.spec.ts -g '(^| )the knowledge review: reject a version with a reason Reject asks why before it sends anything$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend/src`, `public` and mock files were made equal to
the carry's staged tree (the `tree` above). Recorded at 560b1667f, the carry's base. The spec drives the web app's review against the dev mock's reject route, so the breaks are in the web app's review, with the brief's exact commands:
- the mock API: `PORT=3418 node mock-server.js`, a fresh one for each run;
- the app: `VITE_ENABLE_WORKSPACE_DELETE=true VITE_ENABLE_ENGINEERING=true VITE_API_ENDPOINT=http://localhost:3418 npx vite --port 5418 --strictPort --host 127.0.0.1`;
- the tests: `E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<tmp>` and the brief's
  spec and the test's title as `-g`, from the author's `e2e` folder.

The author's tree was not edited. The servers were stopped afterwards.

## Break

An empty reason is sent (the required check in Reject's submit off).

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
@@ -152,7 +152,7 @@
   }
   const submit = () => {
     const text = reason.trim()
-    if (text === '') { setMissing(true); return }
+    if (false) { setMissing(true); return }
     if (!reject.isPending) reject.mutate(text)
   }
   const cancel = () => { returning.current = true; setOpen(false); setReason(''); setMissing(false); reject.reset() }
```

## Red

```
  ✘  1 [admin] › tests/knowledge-reject.spec.ts:36:3 › the knowledge review: reject a version with a reason › Reject asks why before it sends anything (18.8s)
    Error: <step>: <tmp>/screens/<shot>.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toHaveText() failed",
    + ]
  1 failed
```

The step's own `toHaveText` failed, and the step reported it.

## Green

Restored from a byte copy (compared equal to the author's file; vite reloaded it), then three runs, each on a fresh
mock:

```
  ✓  1 [admin] › tests/knowledge-reject.spec.ts:36:3 › the knowledge review: reject a version with a reason › Reject asks why before it sends anything (3.5s)
  1 passed (4.0s)
```

```
  ✓  1 [admin] › tests/knowledge-reject.spec.ts:36:3 › the knowledge review: reject a version with a reason › Reject asks why before it sends anything (3.3s)
  1 passed (3.8s)
```

```
  ✓  1 [admin] › tests/knowledge-reject.spec.ts:36:3 › the knowledge review: reject a version with a reason › Reject asks why before it sends anything (3.4s)
  1 passed (3.9s)
```

## Reasons

- **tests_item**: it opens Reject on the mock's own draft, sends it with no reason, and checks the card's alert and the reason's aria-invalid.
- **real_path**: the real built web app in a browser against the dev mock API (the mock being the gate's e2e edge for the knowledge routes).
- **fails_on_break**: with the check off, the empty reason goes to the mock (which refuses it), so the card's alert does not say to give a reason, at the step's own `toHaveText`.
- **not_tautology**: the labels, versions and texts are the spec's literals and the mock's seeded data.
- **stable_3x**: three green runs, 1 passed each, with no retry. The waits are Playwright's own locator assertions
  and the suite's settle helper.
- **runs_in_gate**: a test in the mock run's spec list (e2e/lib/env.ts MOCK_SPEC_NAMES), named exactly by `-g`; its
  skips (not the mock, not the admin) did not fire.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at toHaveText (22.1s), then green 3/3 (8.1s, 4.7s, 7.0s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
