---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^SourceErasurePanel once moved > names default'"'"'s sources by default'"'"'s profiles, and warns by default'"'"'s schedule, from acme \(7\.606\.00'"'"'s review\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

Once moved, the whole-source dialog reads the schedules of the workspace the admin is in (acme's), not default's, so default's schedule no longer decides the warning.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/SourceErasurePanel.tsx
@@ -119,7 +119,7 @@
   const named = typeof scope === 'object'
   const { data: status } = useQuery({
     queryKey: named ? [...sourcesStatusKey(), scopeKeyPart(scope)] : sourcesStatusKey(),
-    queryFn: () => (named ? api.getSourcesStatus(undefined, scope) : api.getSourcesStatus()),
+    queryFn: () => api.getSourcesStatus(),  // voc-eval break
   })
   const { data: scopedProfiles = [] } = useQuery({
     queryKey: [...sourceProfilesKey(), scopeKeyPart(scope)],
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (12 tests | 1 failed | 11 skipped) 5178ms
   ❯ SourceErasurePanel once moved (6)
     × names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 5176ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)
TestingLibraryElementError: Unable to find role="alert"
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ node_modules/@testing-library/dom/dist/query-helpers.js:86:33
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:156:62
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 171ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 173ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 175ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review).
- **Real path.** Renders the real SourceErasurePanel through the real query hooks and sourceProfilesApi; only fetchApi is routed per scope.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (once moved, the whole-source dialog reads the schedules of the workspace the admin is in (acme's), not default's, so default's schedule no longer decides the warning), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) and its review follow-up dfc3a4852, which this test came with; pre-judged at dfc3a4852).
- **Judged again** by voc-eval2/1 on tree 97457ac0 at 2bd043e0e15f15b525fd00a99a8584b96f222261 with voc-mp-g's 7.611.00 follow-ups patch applied, unstaged (it adds a test to this file, which moved its digest): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
