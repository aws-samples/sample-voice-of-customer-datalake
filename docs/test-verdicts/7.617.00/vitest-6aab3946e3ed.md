---
item: 7.617.00
test: voc-datalake/frontend/src/api/client.test.ts::the agents and workflows calls name the workspace whose agents they are (7.80.00; W1, 7.617.00) > once the deployment has moved into default (the route split, slice E): the current workspace > agents: list
digest: ae9923929a8fd76ad3c14d983bda456348c4fe29c2723044fa4156fc17bf5d51
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/client.test.ts -t '^the agents and workflows calls name the workspace whose agents they are \(7\.80\.00; W1, 7\.617\.00\) > once the deployment has moved into default \(the route split, slice E\): the current workspace > agents: list$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The agents list call is hard-wired to the deployment's scope, so after the move it still sends no X-Workspace-Id while every other agents call names the current workspace.

```diff
diff --git a/voc-datalake/frontend/src/api/agentsApi.ts b/voc-datalake/frontend/src/api/agentsApi.ts
--- a/voc-datalake/frontend/src/api/agentsApi.ts
+++ b/voc-datalake/frontend/src/api/agentsApi.ts
@@ -449,7 +449,7 @@
 }
 
 export const agentsApi = {
-  list: async (): Promise<Agent[]> => normalizeAgentList(await fetchApi<unknown>('/agents')),
+  list: async (): Promise<Agent[]> => normalizeAgentList(await fetchInScope<unknown>('/agents', undefined, 'deployment')), // voc-eval break
   get: async (id: string): Promise<Agent> => requireAgent(await fetchApi<unknown>(agentApiPath(id))),
   create: async (fields: Partial<AgentForm>): Promise<Agent> => requireAgent(await fetchApi<unknown>('/agents', post(fields))),
   update: async (id: string, fields: Partial<AgentForm>): Promise<Agent> =>
```

## Red

```
       × agents: list 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 186 skipped (187)
 FAIL  src/api/client.test.ts > the agents and workflows calls name the workspace whose agents they are (7.80.00; W1, 7.617.00) > once the deployment has moved into default (the route split, slice E): the current workspace > agents: list
AssertionError: expected [ 1, undefined ] to strictly equal [ 1, 'ws_01JCACME0000000000000000A1' ]
- Expected
+ Received
-   "ws_01JCACME0000000000000000A1",
+   undefined,
 ❯ src/api/client.test.ts:562:72
```

## Green

After `agentsApi.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/api/client.test.ts > the agents and workflows calls name the workspace whose agents they are (7.80.00; W1, 7.617.00) > once the deployment has moved into default (the route split, slice E): the current workspace > agents: list 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 186 skipped (187)
```

```
 ✓ src/api/client.test.ts > the agents and workflows calls name the workspace whose agents they are (7.80.00; W1, 7.617.00) > once the deployment has moved into default (the route split, slice E): the current workspace > agents: list 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 186 skipped (187)
```

```
 ✓ src/api/client.test.ts > the agents and workflows calls name the workspace whose agents they are (7.80.00; W1, 7.617.00) > once the deployment has moved into default (the route split, slice E): the current workspace > agents: list 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 186 skipped (187)
```

## Reasons

- **Tests the item.** Agents: list.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the agents list call is hard-wired to the deployment's scope, so after the move it still sends no X-Workspace-Id while every other agents call names the current workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-g's W1c, the 7.569.00 id renamed) at 243444ff4 with 7.617.00's tree, on the 7.569.00 record's break.
