---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)
digest: 64ec3e3a1ddc6faf3bf9da023700c04f656ed2d477ab4c743635a199bd371fb9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (11 tests | 1 failed | 10 skipped) 5197ms
   ❯ SourceErasurePanel once moved (5)
     × names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 5195ms
 Test Files  1 failed (1)
      Tests  1 failed | 10 skipped (11)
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
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 178ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 177ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 177ms
 Test Files  1 passed (1)
      Tests  1 passed | 10 skipped (11)
```

## Reasons

- **Tests the item.** Names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review).
- **Real path.** Renders the real SourceErasurePanel through the real query hooks and sourceProfilesApi; only fetchApi is routed per scope.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (once moved, the whole-source dialog reads the schedules of the workspace the admin is in (acme's), not default's, so default's schedule no longer decides the warning), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) and its review follow-up dfc3a4852, which this test came with; pre-judged at dfc3a4852).
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
