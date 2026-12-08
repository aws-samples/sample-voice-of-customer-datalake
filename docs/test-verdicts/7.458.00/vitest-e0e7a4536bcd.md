---
item: 7.458.00
test: voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.test.tsx::CategoryAccessModal > lists the deployment's categories, the ones its save is checked against (not the current workspace's)
digest: fc2bcd4c072d178ab100b99b1a2ca6723f527e52c0578191ac92d8c34c8153ff
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

category_access's workspace editor: a workspace's admins set what each member sees there, from its Members page (the owner's (i)).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/UserAdmin/CategoryAccessModal.test.tsx -t '^CategoryAccessModal > lists the deployment'"'"'s categories, the ones its save is checked against \(not the current workspace'"'"'s\)$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at f8fa1920e (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx`, `const { data, isLoading } = useCategoriesConfig(place.scope)` became `const { data, isLoading } = useCategoriesConfig('workspace')  // voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD) with voc-lead's four landing fixes staged (tree b769940a), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx b/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx
index 241212168..d8f7c94ab 100644
--- a/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx
+++ b/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx
@@ -74,7 +74,7 @@ function CategoryChecklist({ selected, onToggle, disabled, place }: Readonly<{
   place: AccessPlace
 }>) {
   const { t } = useTranslation('components')
-  const { data, isLoading } = useCategoriesConfig(place.scope)
+  const { data, isLoading } = useCategoriesConfig('workspace')  // voc-eval3 break
   const labels = useDisplayLabels()
   const categories = data?.categories ?? []
   // "Other" (reviews with no category or the fallback one) is not configured but is grantable,
```

## Red

```
 × src/components/UserAdmin/CategoryAccessModal.test.tsx > CategoryAccessModal > lists the deployment's categories, the ones its save is checked against (not the current workspace's) 5133ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
 FAIL  src/components/UserAdmin/CategoryAccessModal.test.tsx > CategoryAccessModal > lists the deployment's categories, the ones its save is checked against (not the current workspace's)
TestingLibraryElementError: Unable to find role="checkbox" and name `/Delivery/`
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ src/components/UserAdmin/CategoryAccessModal.test.tsx > CategoryAccessModal > lists the deployment's categories, the ones its save is checked against (not the current workspace's) 141ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/components/UserAdmin/CategoryAccessModal.test.tsx > CategoryAccessModal > lists the deployment's categories, the ones its save is checked against (not the current workspace's) 143ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/components/UserAdmin/CategoryAccessModal.test.tsx > CategoryAccessModal > lists the deployment's categories, the ones its save is checked against (not the current workspace's) 146ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

`lists the deployment's categories, the ones its save is checked against (not the current workspace's)`. Real path: the web app's own component and API module, rendered with the app's providers over a stubbed fetch; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures. Red on this break at its own assertion; green 3/3 after the restore. Pre-judged at 10:2x (12-08, voc-lead.md) and run again here.
