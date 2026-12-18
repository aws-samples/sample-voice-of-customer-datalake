---
item: 7.615.00
test: voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts::the erasure panels once moved into default > a whole source in acme is acme's own (7.615.00)
digest: e27d53563323c494d94302a220f8a68fe340bdd728e141badeec9f4fdb67b964
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts -g '(^| )the erasure panels once moved into default a whole source in acme is acme'"'"'s own \(7\.615\.00\)$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

A workspace other than default gets default's whole-source panel, not its own (the rule before 7.615.00).

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts b/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
@@ -113,7 +113,7 @@
   moved: boolean, defaultWorkspace: CurrentWorkspace | null, current: CurrentWorkspace | null = null,
   access: WorkspaceAccess = { role: undefined, deploymentAdmin: false },
 ): WholeSourceScope {
-  if (current !== null && current.slug !== DEFAULT_WORKSPACE_SLUG) {
+  if (false) { // voc-eval break
     const choices = workspaceSourceChoices(moved, current.id, access)
     return { scope: choices[0] ?? null, inWorkspace: true, choices }
   }
```

## Red

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:130:3 › the erasure panels once moved into default › a whole source in acme is acme's own (7.615.00)
  1) [admin] › tests/erasure-panels-moved.spec.ts:130:3 › the erasure panels once moved into default › a whole source in acme is acme's own (7.615.00)
    Error: erasure-panels-moved-03-workspace-source: <out>/red/screens/admin-dark-erasure-panels-moved-03-workspace-source.png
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
    [admin] › tests/erasure-panels-moved.spec.ts:130:3 › the erasure panels once moved into default › a whole source in acme is acme's own (7.615.00)
```

## Green

After `erasureScope.ts` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:130:3 › the erasure panels once moved into default › a whole source in acme is acme's own (7.615.00)
  1 passed (4.4s)
```

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:130:3 › the erasure panels once moved into default › a whole source in acme is acme's own (7.615.00)
  1 passed (4.2s)
```

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:130:3 › the erasure panels once moved into default › a whole source in acme is acme's own (7.615.00)
  1 passed (4.5s)
```

## Reasons

- **Tests the item.** A whole source in acme is acme's own (7.615.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a workspace other than default gets default's whole-source panel, not its own (the rule before 7.615.00)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's d382c9b20 and d7510bee3, pre-judged GO by voc-eval2) at 2038bc33e with 7.615.00 and its fixes in the tree, through scripts/mock-e2e.sh. The break is the owner's 12-18 answer undone: from acme the panel is default's again.
