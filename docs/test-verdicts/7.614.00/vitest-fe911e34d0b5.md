---
item: 7.614.00
test: voc-datalake/lambda/stream/src/assistant/session/workspace-member.test.ts::the membership read > says a workspace is active from its META alone, never a member row (7.614.00)
digest: d0f0395049c4adb471e27af48622de6115d0ba6bbecd15be1f07ffaf75f176b7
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

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/session/workspace-member.test.ts -t '^the membership read > says a workspace is active from its META alone, never a member row \(7\.614\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The status read takes any status as live.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts b/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts
@@ -76,7 +76,7 @@
 
 export function createWorkspaceMembership(client: MembershipDocClient, tableName: string): WorkspaceMembership {
   // Fresh, uncached: a run that starts after the workspace is marked `deleting` saves nothing.
-  const isActive = async (workspace: string) => await readWorkspaceStatus(client, tableName, workspace) === 'active';
+  const isActive = async (workspace: string) => (await readWorkspaceStatus(client, tableName, workspace)) !== undefined;  // voc-eval break
   return {
     async isMember(workspace, sub) {
       const { role: stored } = await readWorkspaceRow(client, tableName, { pk: `WS#${workspace}`, sk: `MEMBER#${sub}` },
```

## Red

```
     × says a workspace is active from its META alone, never a member row (7.614.00) 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 18 skipped (19)
 FAIL  src/assistant/session/workspace-member.test.ts > the membership read > says a workspace is active from its META alone, never a member row (7.614.00)
AssertionError: expected [ true, true, false ] to strictly equal [ true, false, false ]
- Expected
+ Received
-   false,
+   true,
 ❯ src/assistant/session/workspace-member.test.ts:104:8
```

## Green

After `workspace-member.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/session/workspace-member.test.ts > the membership read > says a workspace is active from its META alone, never a member row (7.614.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 18 skipped (19)
```

```
 ✓ src/assistant/session/workspace-member.test.ts > the membership read > says a workspace is active from its META alone, never a member row (7.614.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 18 skipped (19)
```

```
 ✓ src/assistant/session/workspace-member.test.ts > the membership read > says a workspace is active from its META alone, never a member row (7.614.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 18 skipped (19)
```

## Reasons

- **Tests the item.** Says a workspace is active from its META alone, never a member row (7.614.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the status read takes any status as live), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO).
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO). Recorded again at 83d086ada with voc-mp-d's 3a7aede7a and b94df5d6a in the tree (the e2e's shared signInAsMockCaller and the jscpd helpers moved its digest; both test-only, pre-judged GO): the same break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
