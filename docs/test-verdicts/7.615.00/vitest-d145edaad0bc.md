---
item: 7.615.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.workspace-deleted.test.ts::a chat run whose workspace is deleted while it runs > reads no status outside a workspace
digest: 15ed98462780d4d1f45c180c06ee4feb59b1d6ea43d3db471ff6dc3436b4ed76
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.workspace-deleted.test.ts -t '^a chat run whose workspace is deleted while it runs > reads no status outside a workspace$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A run outside any workspace gets a status check too (of the empty name).

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts b/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts
--- a/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts
+++ b/voc-datalake/lambda/stream/src/assistant/session/workspace-member.ts
@@ -97,7 +97,7 @@
 export function workspaceLiveCheck(membership: WorkspaceMembership | undefined,
   claims: Pick<CallerClaims, 'voc:workspace'>): { workspaceLive?: () => Promise<boolean> } {
   const named = claims['voc:workspace']?.trim() ?? '';
-  if (named === '' || membership === undefined) return {};
+  if (membership === undefined) return {}; // voc-eval break
   return { workspaceLive: () => membership.isActive(named) };
 }
```

## Red

```
     × reads no status outside a workspace 18ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/assistant/runtime/run.workspace-deleted.test.ts > a chat run whose workspace is deleted while it runs > reads no status outside a workspace
AssertionError: expected { reads: +0, statusReads: +0, …(2) } to strictly equal { reads: 2, statusReads: +0, …(2) }
- Expected
+ Received
-   "error": undefined,
-   "finished": true,
-   "reads": 2,
+   "error": "Workspace not found",
+   "finished": false,
+   "reads": 0,
 ❯ src/assistant/runtime/run.workspace-deleted.test.ts:92:8
```

## Green

After `workspace-member.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/runtime/run.workspace-deleted.test.ts > a chat run whose workspace is deleted while it runs > reads no status outside a workspace 15ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/runtime/run.workspace-deleted.test.ts > a chat run whose workspace is deleted while it runs > reads no status outside a workspace 15ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/assistant/runtime/run.workspace-deleted.test.ts > a chat run whose workspace is deleted while it runs > reads no status outside a workspace 15ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Reads no status outside a workspace.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a run outside any workspace gets a status check too (of the empty name)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's a88d338a1, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
