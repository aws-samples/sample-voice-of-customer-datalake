---
item: 7.615.00
test: voc-datalake/frontend/src/api/workspaceDeleteApi.lockstep.test.ts::the delete dialog's numbers mirror lambda/shared > WORKSPACE_LINK_MINUTES is the last link's end: the longest link plus the window, rounded up
digest: 8121cf620245792bee6812b2f59eaca9a4cd95d29e3f8bd24946ff3bcc336417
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/workspaceDeleteApi.lockstep.test.ts -t '^the delete dialog'"'"'s numbers mirror lambda\/shared > WORKSPACE_LINK_MINUTES is the last link'"'"'s end: the longest link plus the window, rounded up$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The dialog's minutes under the last link's end.

```diff
diff --git a/voc-datalake/frontend/src/api/workspaceDeleteApi.ts b/voc-datalake/frontend/src/api/workspaceDeleteApi.ts
--- a/voc-datalake/frontend/src/api/workspaceDeleteApi.ts
+++ b/voc-datalake/frontend/src/api/workspaceDeleteApi.ts
@@ -55,4 +55,4 @@
  * which the API still signs one (`MEMBERSHIP_TTL_SECONDS`), rounded up to a minute (LOCKSTEP:
  * workspaceDeleteApi.lockstep.test.ts).
  */
-export const WORKSPACE_LINK_MINUTES = 16
+export const WORKSPACE_LINK_MINUTES = 15  // voc-eval break
```

## Red

```
     × WORKSPACE_LINK_MINUTES is the last link's end: the longest link plus the window, rounded up 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
 FAIL  src/api/workspaceDeleteApi.lockstep.test.ts > the delete dialog's numbers mirror lambda/shared > WORKSPACE_LINK_MINUTES is the last link's end: the longest link plus the window, rounded up
AssertionError: expected 15 to be 16 // Object.is equality
- Expected
+ Received
- 16
+ 15
 ❯ src/api/workspaceDeleteApi.lockstep.test.ts:65:36
```

## Green

After `workspaceDeleteApi.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/api/workspaceDeleteApi.lockstep.test.ts > the delete dialog's numbers mirror lambda/shared > WORKSPACE_LINK_MINUTES is the last link's end: the longest link plus the window, rounded up 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/api/workspaceDeleteApi.lockstep.test.ts > the delete dialog's numbers mirror lambda/shared > WORKSPACE_LINK_MINUTES is the last link's end: the longest link plus the window, rounded up 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/api/workspaceDeleteApi.lockstep.test.ts > the delete dialog's numbers mirror lambda/shared > WORKSPACE_LINK_MINUTES is the last link's end: the longest link plus the window, rounded up 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** WORKSPACE_LINK_MINUTES is the last link's end: the longest link plus the window, rounded up.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the dialog's minutes under the last link's end), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's 250992f78, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
