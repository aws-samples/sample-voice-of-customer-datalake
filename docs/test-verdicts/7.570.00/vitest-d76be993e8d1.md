---
item: 7.570.00
test: voc-datalake/frontend/src/pages/Settings/DataGovernanceSections.test.tsx::Source policies once the deployment has moved into default > says the profiles are default's, linking to default's settings
digest: 0c403735c7988df776850f96b3efcc29497c5ec05b85884b866e87db31f680b9
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 25bdf7c73
tree: 028bb3d35e3f3f2d2a8644151d8770bffa8e46ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's Sources item (docs/multi-workspace.md (e4), owed before run --apply is lifted), right after slice E.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/DataGovernanceSections.test.tsx -t '^Source policies once the deployment has moved into default > says the profiles are default'"'"'s, linking to default'"'"'s settings$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

Once moved, the notice links to default's Administration page instead of default's workspace settings, where the profiles are edited.

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/DataGovernanceSections.tsx b/voc-datalake/frontend/src/pages/Settings/DataGovernanceSections.tsx
--- a/voc-datalake/frontend/src/pages/Settings/DataGovernanceSections.tsx
+++ b/voc-datalake/frontend/src/pages/Settings/DataGovernanceSections.tsx
@@ -55,7 +55,7 @@
     <Section icon={ShieldCheck} title={t('sources.title')} description={t('sources.description')}>
       {moved ? (
         <>
-          <MovedToDefaultNotice path="/workspace-settings" />
+          <MovedToDefaultNotice path="/admin" />{/* voc-eval break */}
           <ConfigScopeContext.Provider value="deployment"><MovedSourcePolicies erasureId={erasureId} /></ConfigScopeContext.Provider>
         </>
       ) : (
```

## Red

```
     × says the profiles are default's, linking to default's settings 92ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/pages/Settings/DataGovernanceSections.test.tsx > Source policies once the deployment has moved into default > says the profiles are default's, linking to default's settings
Error: expect(element).toHaveAttribute("href", "/workspace/default/workspace-settings") // element.getAttribute("href") === "/workspace/default/workspace-settings"
Expected the element to have attribute:
Received:
 ❯ src/pages/Settings/DataGovernanceSections.test.tsx:50:8
```

The failure is the test's own expectation, shown above.

## Green

After `DataGovernanceSections.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Settings/DataGovernanceSections.test.tsx > Source policies once the deployment has moved into default > says the profiles are default's, linking to default's settings 86ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/Settings/DataGovernanceSections.test.tsx > Source policies once the deployment has moved into default > says the profiles are default's, linking to default's settings 81ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/Settings/DataGovernanceSections.test.tsx > Source policies once the deployment has moved into default > says the profiles are default's, linking to default's settings 84ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Says the profiles are default's, linking to default's settings.
- **Real path.** The real SourcePoliciesSection and MovedToDefaultNotice with the real moved flag; MovedSourcePolicies and SourcesManager are the test's stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (once moved, the notice links to default's Administration page instead of default's workspace settings, where the profiles are edited), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
