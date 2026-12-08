---
item: 7.458.00
test: voc-datalake/frontend/e2e/tests/workspace-category-access.spec.ts::Members → Category access > the workspace's row reads back, and the deployment's row is untouched
digest: 07e6079a3d6fa949330ff2c7d5dc32770755ce925eb65a341257adcab1330818
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's admins set a member's category access on the workspace's Members page: the row is the workspace's own, named by `X-Workspace-Id` and the member's sub, and the deployment's row is untouched.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-category-access.spec.ts -g '(^| )Members → Category access the workspace'"'"'s row reads back, and the deployment'"'"'s row is untouched$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend` and `scripts` were made equal to train 28's frozen tip (the `tree` above), with its staged landing fix (tree 7b4f5c9c) overlaid, through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), narrowed by `-g`, `--retries=0`, one worker. The author's tree was not edited; the servers were stopped after each run.

## Break

The Category access dialog opens on every category whatever the stored grant says, so a saved limit does not read back.

```diff
diff --git a/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx b/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx
--- a/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx
+++ b/voc-datalake/frontend/src/components/UserAdmin/CategoryAccessModal.tsx
@@ -153,7 +153,7 @@
   const { t } = useTranslation('components')
   const queryClient = useQueryClient()
   const invalidateFeedbackData = useInvalidateFeedbackData()
-  const [all, setAll] = useState(grant.all)
+  const [all, setAll] = useState(true)  // voc-eval break
   const [selected, setSelected] = useState<ReadonlySet<string>>(new Set(grant.categories))
   const [sourceGrant, setSourceGrant] = useState<SourceGrant>(grant.sourceGrant)
   const save = useMutation({
```

## Red

```
[1/1] [admin] › tests/workspace-category-access.spec.ts:84:3 › Members → Category access › the workspace's row reads back, and the deployment's row is untouched
  1) [admin] › tests/workspace-category-access.spec.ts:84:3 › Members → Category access › the workspace's row reads back, and the deployment's row is untouched
    expect(received).toEqual(expected) // deep equality
    + Received  + 3
    + Array [
    +   "Error: expect(locator).toBeChecked() failed",
    + ]
      115 | export async function assertStep(page: Page, role: Role, step: string, action: (recorder: StepRecorder) => Promise<void>): Promise<void> {
      116 |   const { record, problems } = await runStep({ page, role, theme: 'dark', step, action })
    > 117 |   expect(problems, `${step}: ${record.screenshot ?? ''}`).toEqual([])
      118 | }
      119 |
      120 | export function site(pathname: string): string {
  1 failed
    [admin] › tests/workspace-category-access.spec.ts:84:3 › Members → Category access › the workspace's row reads back, and the deployment's row is untouched
```

The spec's own assertion failed (the radio's `toBeChecked`), shown above.

## Green

Three runs on the tree as it is (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/workspace-category-access.spec.ts:84:3 › Members → Category access › the workspace's row reads back, and the deployment's row is untouched
  1 passed (3.3s)
```

```
[1/1] [admin] › tests/workspace-category-access.spec.ts:84:3 › Members → Category access › the workspace's row reads back, and the deployment's row is untouched
  1 passed (3.4s)
```

```
[1/1] [admin] › tests/workspace-category-access.spec.ts:84:3 › Members → Category access › the workspace's row reads back, and the deployment's row is untouched
  1 passed (3.4s)
```

## Reasons

- **tests_item**: the spec saves Vic's limit to one category in Acme through the API first (so it runs alone), then opens the dialog: only the selected categories are on and the one category is ticked; Administration's row for Vic (no header) still reads every category.
- **real_path**: the real app (Vite over the scratch frontend) against the dev mock's fictional workspaces, driven
  through the page; what it asserts is the app's own (its dialogs, its requests, its notices).
- **fails_on_break**: with the break above the spec fails at its own check that the saved limit reads back.
- **not_tautology**: the names, ids and sentences are the spec's literals and the mock's seed; what was saved is read
  back from the mock.
- **stable_3x**: three green runs with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list (e2e/lib/mock-specs.ts), named by `-g`, run alone on its own fresh
  mock; its skips (not the mock, not the admin) did not fire.
- **Judged** by voc-eval/248 on voc-lead's train 28 as 7.458.00 (at f8fa1920e, tree fd6b0120; staged tree 7b4f5c9c), taken
  with voc-eval3's agreement: the Break, Red and Green above are this run's.
