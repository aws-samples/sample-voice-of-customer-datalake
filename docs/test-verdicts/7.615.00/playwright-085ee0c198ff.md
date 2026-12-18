---
item: 7.615.00
test: voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts::the erasure panels once moved into default > a whole source is erased in default, from default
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/erasure-panels-moved.spec.ts -g '(^| )the erasure panels once moved into default a whole source is erased in default, from default$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

Once moved, default's whole-source erasure goes to the deployment, not to default.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts b/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
@@ -118,7 +118,7 @@
     return { scope: choices[0] ?? null, inWorkspace: true, choices }
   }
   if (!moved) return { scope: 'deployment' }
-  return { scope: defaultWorkspace?.role === 'admin' ? { workspaceId: defaultWorkspace.id } : null }
+  return { scope: 'deployment' } // voc-eval break
 }
 
 /** {@link wholeSourceScope} for a component: `pending` while the caller's workspaces are read (once moved, or in a
```

## Red

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:89:3 › the erasure panels once moved into default › a whole source is erased in default, from default
  1) [admin] › tests/erasure-panels-moved.spec.ts:89:3 › the erasure panels once moved into default › a whole source is erased in default, from default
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
    [admin] › tests/erasure-panels-moved.spec.ts:89:3 › the erasure panels once moved into default › a whole source is erased in default, from default
```

## Green

After `erasureScope.ts` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:89:3 › the erasure panels once moved into default › a whole source is erased in default, from default
  1 passed (4.3s)
```

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:89:3 › the erasure panels once moved into default › a whole source is erased in default, from default
  1 passed (4.4s)
```

```
[1/1] [admin] › tests/erasure-panels-moved.spec.ts:89:3 › the erasure panels once moved into default › a whole source is erased in default, from default
  1 passed (4.4s)
```

## Reasons

- **Tests the item.** A whole source is erased in default, from default.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (once moved, default's whole-source erasure goes to the deployment, not to default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's d382c9b20 and d7510bee3, pre-judged GO by voc-eval2) at 2038bc33e with 7.615.00 and its fixes in the tree, through scripts/mock-e2e.sh. It holds the rule of 7.606.00's "…from acme" (rejected as split, retired) where the owner's 12-18 answer still applies it, in default; its earlier record's Break (the start naming another scope than default's) is this one in today's code.
