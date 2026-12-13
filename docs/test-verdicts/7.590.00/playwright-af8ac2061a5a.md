---
item: 7.590.00
test: voc-datalake/frontend/e2e/tests/workspaces.spec.ts::workspaces > a deployment moved into default > from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
digest: f1e4e475a212ec47d3f66e603014f50f40a213f1b0c2e1e42da9f766095182ce
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---
## Item

3g3-c Option A's rest, slice 3: the engineering agents in default after the move (docs/multi-workspace.md, 3g3-c; the route split's "until 3g3-c"). Nothing changes while the engineering scope is the literal `default` but three things that were wrong already: an engineering call from the web app or MCP inside a workspace no longer sends that workspace's header (with the projects seam on it answered 409 `not_per_workspace_yet`), M2's `agents` step copies the engineering agents and flows instead of refusing them, and a token minted in a workspace is no longer offered the engineering tools. Once M3's step 7 deploy makes the scope default's id (`-c engineeringWorkspace`), the engineering agents act in default, for default's admins.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspaces.spec.ts -g '(^| )workspaces a deployment moved into default from \/agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme$'
```

Run on the dev mock of a scratch tree whose files were made equal to ad1817090 (the `tree` above), through the
repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder
with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree
was not edited.

## Break

The web app's `requestScope` sends every call as its caller asked: once the deployment has moved, the engineering family's calls inside acme name acme too.

```diff
--- a/voc-datalake/frontend/src/api/client.ts
+++ b/voc-datalake/frontend/src/api/client.ts
@@ -1,1 +1,1 @@
-  return ENGINEERING_PATH.test(endpoint) && !PER_WORKSPACE_PATH.test(endpoint) ? engineeringCallScope() : asked
+  return asked // voc-eval break
```

## Red

```
[1/1] [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
  1) [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme 
    Error: workspaces-05-moved-agents: <out>/screens/admin-dark-workspaces-05-moved-agents.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    +   "Error: /agents/engineering/connections: ws_01JCACME0000000000000000A1, /agents/engineering/github-apps: ws_01JCACME0000000000000000A1, /agents/engineering/issues-source: (none), /agents/engineering/runs: ws_01JCACME0000000000000000A1, /agents/engineering/skills: ws_01JCACME0000000000000000A1, /agents/engineering/readiness: ws_01JCACME0000000000000000A1, /agents/engineering/readiness: ws_01JCACME00",
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-f8d98-ther-agents-call-names-acme-admin/error-context.md
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-f8d98-ther-agents-call-names-acme-admin/error-context.md
    Error Context: <out>/artifacts/workspaces-workspaces-a-de-f8d98-ther-agents-call-names-acme-admin/error-context.md
  1 failed
    [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme 
```

The spec's own assertion failed, shown above: `assertStep` gathered the step's `toStrictEqual(['(none)'])` for the engineering family: they went with acme's id.

## Green

After `client.ts` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with
no retry:

```
[1/1] [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
  1 passed (5.0s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
  1 passed (5.1s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
  1 passed (5.1s)
```

## Reasons

- **tests_item**: the step is the item's rule after the mock's move: from /agents the picker shows; inside acme the engineering family's calls go with no workspace and every other agents call names acme.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock, driven through the page; what it
  asserts is the app's own (its rows, its request headers).
- **fails_on_break**: with the break above the spec fails at its own assertion, after the page drew.
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; the break changes only
  the product line above.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock; the step has no skip.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090, tree 87e705c5), the first record
  of this test. Pre-judged GO by voc-eval/248 on 0f598de3b (slice 3, as 7.602.00), on this same break.
