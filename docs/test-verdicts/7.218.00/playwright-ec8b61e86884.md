---
item: 7.218.00
test: voc-datalake/frontend/e2e/tests/knowledge-reworded.spec.ts::the knowledge review: a claim said again in other words > is listed beside the kept claim, with how to take its wording, and nothing is flagged
digest: 22c510d34f15c513f300d9915132c6357d5e56c278d962e681fd602b9f6ec55e
verdict: ACCEPT
evaluator: voc-eval/124
author: voc-mp-b/author
sha: ff5ea2493
tree: 6bd1e186b1fbabd53ff9d271f3e139866c748eea
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

On the knowledge review, a refresh's draft lists a claim it said again in other words under "Said again in other words by this refresh (not applied)", with the line on checking it and taking the new wording, beside the kept claim, which stands; nothing is flagged.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/knowledge-reworded.spec.ts -g '(^| )the knowledge review: a claim said again in other words is listed beside the kept claim, with how to take its wording, and nothing is flagged$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend/src`, `public` and mock files were made equal to
the carry's staged tree (the `tree` above). Recorded at ff5ea2493, the carry's base. The spec drives the web app's knowledge review against the dev mock's refresh draft, whose Architecture document holds the section in the words the reduce writes; the web app has no 7.218.00 code (it shows a version's Markdown as it is), so the break is in the review's read of the version the approver chose, with the brief's exact commands:
- the mock API: `PORT=3418 node mock-server.js`, a fresh one for each run;
- the app: `VITE_ENABLE_WORKSPACE_DELETE=true VITE_ENABLE_ENGINEERING=true VITE_API_ENDPOINT=http://localhost:3418 npx vite --port 5418 --strictPort --host 127.0.0.1`;
- the tests: `E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<tmp>` and the brief's
  spec and the test's title as `-g`, from the author's `e2e` folder.

The author's tree was not edited. The servers were stopped afterwards.

## Break

The review reads the approved version's document, not the version the approver chose.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
@@ -67,7 +67,7 @@
   connection: string; pkg: KnowledgePackage; version: PackVersion; kind: KnowledgeKind; view: View
 }>) {
   const { t } = useTranslation('agents')
-  const read = usePackVersion(connection, pkg.segment, version.version)
+  const read = usePackVersion(connection, pkg.segment, pkg.approved_version)
   const approvedVersion = view === 'compare' && pkg.approved_version !== version.version ? pkg.approved_version : null
   const approved = usePackVersion(connection, pkg.segment, approvedVersion)
   const failed = [read, approved].find((query) => query.isError) ?? null
```

## Red

```
  ✘  1 [admin] › tests/knowledge-reworded.spec.ts:26:3 › the knowledge review: a claim said again in other words › is listed beside the kept claim, with how to take its wording, and nothing is flagged (18.5s)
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
  ✓  1 [admin] › tests/knowledge-reworded.spec.ts:26:3 › the knowledge review: a claim said again in other words › is listed beside the kept claim, with how to take its wording, and nothing is flagged (3.5s)
  1 passed (3.9s)
```

```
  ✓  1 [admin] › tests/knowledge-reworded.spec.ts:26:3 › the knowledge review: a claim said again in other words › is listed beside the kept claim, with how to take its wording, and nothing is flagged (3.3s)
  1 passed (3.8s)
```

```
  ✓  1 [admin] › tests/knowledge-reworded.spec.ts:26:3 › the knowledge review: a claim said again in other words › is listed beside the kept claim, with how to take its wording, and nothing is flagged (3.4s)
  1 passed (3.9s)
```

## Reasons

- **tests_item**: it opens the repository pack's v2 (the refresh's draft) on the review, reads its Architecture, and checks the section's heading, its help line, the rewording, the kept claim and that no flag section is shown
- **real_path**: the real built web app in a browser against the dev mock, which serves the draft's document as the runtime's reduce renders it (the section's making is pinned by test_reduce_paraphrase.py)
- **fails_on_break**: with the approved version read, the draft's section is never shown
- **not_tautology**: the labels, versions and texts are the spec's literals and the mock's seeded data.
- **stable_3x**: three green runs, 1 passed each, with no retry. The waits are Playwright's own locator assertions
  and the suite's settle helper.
- **runs_in_gate**: a test in the mock run's spec list (e2e/lib/env.ts MOCK_SPEC_NAMES), named exactly by `-g`; its
  skips (not the mock, not the admin) did not fire.A first break I tried, the document switcher a no-op (7.210.00's v7175_d), left it green: Architecture is the switcher's default document, so the spec never needs it.
