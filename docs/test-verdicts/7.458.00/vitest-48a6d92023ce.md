---
item: 7.458.00
test: voc-datalake/frontend/src/pages/Members/MemberAccess.test.tsx::Members → a member's category access, for a workspace admin > lists this workspace's own categories and sources and says where the access applies
digest: 15ebef4e89ba1ded026db5e71aa88f7d78fecb92a2dfb6a5d777e27328f0a76e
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Members/MemberAccess.test.tsx -t '^Members → a member'"'"'s category access, for a workspace admin > lists this workspace'"'"'s own categories and sources and says where the access applies$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run
changes), from the root of my scratch tree at f8fa1920e (the same code as voc-mp-work's HEAD).

## Break

In `voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx`, `const { data, isLoading } = useCategoriesConfig(place.scope)` became `const { data, isLoading } = useCategoriesConfig('deployment')  // voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD) with voc-lead's four landing fixes staged (tree b769940a), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx b/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx
index 241212168..b4149b45b 100644
--- a/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx
+++ b/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx
@@ -74,7 +74,7 @@ function CategoryChecklist({ selected, onToggle, disabled, place }: Readonly<{
   place: AccessPlace
 }>) {
   const { t } = useTranslation('components')
-  const { data, isLoading } = useCategoriesConfig(place.scope)
+  const { data, isLoading } = useCategoriesConfig('deployment')  // voc-eval3 break
   const labels = useDisplayLabels()
   const categories = data?.categories ?? []
   // "Other" (reviews with no category or the fallback one) is not configured but is grantable,
```

## Red

```
 × src/pages/Members/MemberAccess.test.tsx > Members → a member's category access, for a workspace admin > lists this workspace's own categories and sources and says where the access applies 198ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/pages/Members/MemberAccess.test.tsx > Members → a member's category access, for a workspace admin > lists this workspace's own categories and sources and says where the access applies
AssertionError: expected Set{ 'deployment', 'workspace' } to strictly equal Set{ 'workspace' }
```

## Green

Three runs after restoring the file (byte-equal), one at a time.

```
 ✓ src/pages/Members/MemberAccess.test.tsx > Members → a member's category access, for a workspace admin > lists this workspace's own categories and sources and says where the access applies 197ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/Members/MemberAccess.test.tsx > Members → a member's category access, for a workspace admin > lists this workspace's own categories and sources and says where the access applies 194ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/Members/MemberAccess.test.tsx > Members → a member's category access, for a workspace admin > lists this workspace's own categories and sources and says where the access applies 194ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

`lists this workspace's own categories and sources and says where the access applies`. Real path: the web app's own component and API module, rendered with the app's providers over a stubbed fetch; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures. Red on this break at its own assertion; green 3/3 after the restore. Pre-judged at 10:2x (12-08, voc-lead.md) and run again here.
