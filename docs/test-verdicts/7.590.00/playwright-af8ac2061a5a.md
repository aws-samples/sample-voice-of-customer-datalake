---
item: 7.590.00
test: voc-datalake/frontend/e2e/tests/workspaces.spec.ts::workspaces > a deployment moved into default > from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
digest: f44800e87f69352325c7390b52444afc6d232bae041ee1edefe2c7ec81f9872c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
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
@@ -224,1 +224,1 @@
-  return ENGINEERING_PATH.test(endpoint) && !PER_WORKSPACE_PATH.test(endpoint) ? engineeringCallScope() : asked
+  return asked // voc-eval break
```

## Red

```
[1/1] [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
  1) [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme 
    Error: workspaces-05-moved-agents: <e2e-out>/screens/admin-dark-workspaces-05-moved-agents.png
    expect(received).toEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "Error: /agents/engineering/connections: ws_01JCACME0000000000000000A1, /agents/engineering/github-apps: ws_01JCACME0000000000000000A1, /agents/engineering/issues-source: (none), /agents/engineering/runs: ws_01JCACME0000000000000000A1, /agents/engineering/skills: ws_01JCACME0000000000000000A1, /agents/engineering/readiness: ws_01JCACME0000000000000000A1, /agents/engineering/readiness: ws_01JCACME00",
    + ]
  1 failed
    [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
  1 passed (4.8s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
  1 passed (4.7s)
```

```
[1/1] [admin] › tests/workspaces.spec.ts:199:5 › workspaces › a deployment moved into default › from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme
  1 passed (4.7s)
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
- **Judged again** by voc-eval2/1 on tree a3204a8a at f2bcc5d58 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 12:09 split of train 61's records.
