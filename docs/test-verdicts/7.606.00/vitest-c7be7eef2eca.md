---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)
digest: 6c9ff477d30f87373dbb72b2ca92617132f146eb62fb5ccae7dc184d6a08c285
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
sha: 5115aaa68
tree: 434fb577fee33b55284e33da1327ae269c78df43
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
@@ -111,7 +111,7 @@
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
     × names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 5165ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)
TestingLibraryElementError: Unable to find role="alert"
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:156:62
```

## Green

After `SourceErasurePanel.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 162ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 164ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 163ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** Names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review).
- **Real path.** Renders the real SourceErasurePanel through the real query hooks and sourceProfilesApi; only fetchApi is routed per scope.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (once moved, the whole-source dialog reads the schedules of the workspace the admin is in (acme's), not default's, so default's schedule no longer decides the warning), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) and its review follow-up dfc3a4852, which this test came with; pre-judged at dfc3a4852).
- **Judged again** by voc-eval/248 on voc-lead's landing fixes at 5115aaa68 (the validate over 7.606.00 to 7.609.00): they edited this test's file (its duplicated setup shared), which moved its digest. The Break is the earlier verdict's own; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
