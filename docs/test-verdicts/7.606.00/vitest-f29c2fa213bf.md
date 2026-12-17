---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::erasureScope > finds default by its slug, and keys each scope's list apart
digest: ca3b88a404289f0aa9aa7649d81522a09fff1132880deafa2bf23e5726b2209b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 2bd043e0e15f15b525fd00a99a8584b96f222261
tree: 97457ac0959f22c51cfc07fe60049b81397f0906
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's (e4) follow-up (TENETS D5): once the deployment has moved into default, Administration's "Delete all data from a source" still sent the erasure as the deployment's, which the server…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^erasureScope > finds default by its slug, and keys each scope'"'"'s list apart$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A caller who is not a member of default gets their first workspace treated as default.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts b/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
@@ -30,7 +30,7 @@
 
 /** The migration's default among `workspaces` (its slug), or null when the caller is not a member of it. */
 export function defaultWorkspaceOf(workspaces: readonly CurrentWorkspace[]): CurrentWorkspace | null {
-  return workspaces.find((workspace) => workspace.slug === DEFAULT_WORKSPACE_SLUG) ?? null
+  return workspaces.find((workspace) => workspace.slug === DEFAULT_WORKSPACE_SLUG) ?? workspaces[0] ?? null  // voc-eval break
 }
 
 /** Where a whole-source erasure goes: its scope, or `null` when nothing may be sent. */
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (12 tests | 1 failed | 11 skipped) 9ms
   ❯ erasureScope (3)
     × finds default by its slug, and keys each scope's list apart 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > erasureScope > finds default by its slug, and keys each scope's list apart
AssertionError: expected { …(4) } to be null
- Expected:
+ Received:
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:114:40
    113|     expect(defaultWorkspaceOf([ACME, DEFAULT])).toBe(DEFAULT)
    114|     expect(defaultWorkspaceOf([ACME])).toBeNull()
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > erasureScope > finds default by its slug, and keys each scope's list apart 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > erasureScope > finds default by its slug, and keys each scope's list apart 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > erasureScope > finds default by its slug, and keys each scope's list apart 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Finds default by its slug, and keys each scope's list apart.
- **Real path.** A plausible fallback someone might add, which would let an admin of another workspace erase a whole source there as if it were default's.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a caller who is not a member of default gets their first workspace treated as default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 97457ac0 at 2bd043e0e15f15b525fd00a99a8584b96f222261 with voc-mp-g's 7.611.00 follow-ups patch applied, unstaged (it adds a test to this file, which moved its digest): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
