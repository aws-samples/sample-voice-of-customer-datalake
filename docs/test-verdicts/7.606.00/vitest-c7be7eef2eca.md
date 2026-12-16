---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)
digest: c93359996f2025136bc3d99e13fdfac32bf87835f677d8413a47d9172dc3c0e2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
sha: 83655e7cd
tree: 177d05f2612069a3c25e6179e7b70aaeb76dba69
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
     × names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 5157ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)
TestingLibraryElementError: Unable to find role="alert"
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:153:62
```

## Green

After `SourceErasurePanel.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 159ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 161ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review) 155ms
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
