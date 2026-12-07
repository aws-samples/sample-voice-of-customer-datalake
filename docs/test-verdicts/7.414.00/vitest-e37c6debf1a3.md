---
item: 7.414.00
test: voc-datalake/frontend/src/pages/Library/Library.test.tsx::outside a workspace once projects are per workspace > offers no project filter and reads no projects (the projects API answers 409 there)
digest: 2ea8ee59b0ee9db9e8a09235c63025039b1509554829785f7228a561d19da244
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Library page and an interview's Save to Library follow the projects' switch, and Save to Library no longer fails inside a workspace.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Library/Library.test.tsx -t '^outside a workspace once projects are per workspace > offers no project filter and reads no projects \(the projects API answers 409 there\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 18's frozen tip (the `tree` above), recorded at a2c912d05.

## Break

The Library page reads and offers projects wherever it is, outside a workspace after the switch too (where the projects API answers 409).

```diff
diff --git a/voc-datalake/frontend/src/pages/Library/Library.tsx b/voc-datalake/frontend/src/pages/Library/Library.tsx
--- a/voc-datalake/frontend/src/pages/Library/Library.tsx
+++ b/voc-datalake/frontend/src/pages/Library/Library.tsx
@@ -46,7 +46,7 @@
   const { t } = useTranslation('library')
   const workspace = useCurrentWorkspace()
   const canWrite = workspace?.role !== 'viewer'
-  const projects = useProjectOptions(useProjectsLinkable(), workspace?.id ?? null)
+  const projects = useProjectOptions(true, workspace?.id ?? null)
   const [filters, setFilters] = useState<LibraryFilters>(DEFAULT_FILTERS)
   const [uploading, setUploading] = useState(false)
   const search = useDebouncedValue(filters.search.trim())
```

## Red

```
     × offers no project filter and reads no projects (the projects API answers 409 there) 137ms
 Test Files  1 failed (1)
      Tests  1 failed | 21 skipped (22)
 FAIL  src/pages/Library/Library.test.tsx > outside a workspace once projects are per workspace > offers no project filter and reads no projects (the projects API answers 409 there)
Error: expect(element).not.toBeInTheDocument()
expected document not to contain element, found <select
 ❯ src/pages/Library/Library.test.tsx:225:69
```

The failure is the test's own expectation, shown above.

## Green

After `Library.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Library/Library.test.tsx > outside a workspace once projects are per workspace > offers no project filter and reads no projects (the projects API answers 409 there) 130ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Library/Library.test.tsx > outside a workspace once projects are per workspace > offers no project filter and reads no projects (the projects API answers 409 there) 130ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Library/Library.test.tsx > outside a workspace once projects are per workspace > offers no project filter and reads no projects (the projects API answers 409 there) 130ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

## Reasons

- **Tests the item.** Offers no project filter and reads no projects (the projects API answers 409 there).
- **Real path.** The web app's own Library page, project links rule, Save to Library hook and session dialog, rendered as the app renders them with the API's answers faked at fetch; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the Library page reads and offers projects wherever it is, outside a workspace after the switch too (where the projects API answers 409)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
