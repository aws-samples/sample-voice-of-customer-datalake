---
item: 7.623.00
test: voc-datalake/frontend/src/components/CategoriesManager/ReprocessPanel.test.tsx::ReprocessPanel > resumes a job a model-check refusal stopped, with one Resume
digest: b7fbe6cfff911981d34072581be511cb412e420d84e3d6b838f2cefd8e3046ca
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: b737a8ada
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/CategoriesManager/ReprocessPanel.test.tsx -t '^ReprocessPanel > resumes a job a model-check refusal stopped, with one Resume$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The job's Resume row offers Resume to a resumable job only when it stopped at the ceiling (or was handed back), as before the fix, so a partial job a model-check refusal stopped gets no Resume.

```diff
diff --git a/voc-datalake/frontend/src/components/CategoriesManager/ReprocessJobProgress.tsx b/voc-datalake/frontend/src/components/CategoriesManager/ReprocessJobProgress.tsx
--- a/voc-datalake/frontend/src/components/CategoriesManager/ReprocessJobProgress.tsx
+++ b/voc-datalake/frontend/src/components/CategoriesManager/ReprocessJobProgress.tsx
@@ -80,7 +80,7 @@
 function ResumeRow({ job, onResume, resuming }: Readonly<Pick<JobProgressProps, 'job' | 'onResume' | 'resuming'>>) {
   const { t, i18n } = useTranslation('components')
   const handedBack = job.resumable_job_id !== undefined
-  const canResume = onResume !== undefined && (job.resumable || handedBack)
+  const canResume = onResume !== undefined && ((job.resumable && job.stopped_at_ceiling) || handedBack)
   if (!job.stopped_at_ceiling && !handedBack && !canResume) return null
   return (
     <div className="flex flex-wrap items-center gap-2">
```

## Red

```
     × resumes a job a model-check refusal stopped, with one Resume 124ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/components/CategoriesManager/ReprocessPanel.test.tsx > ReprocessPanel > resumes a job a model-check refusal stopped, with one Resume
AssertionError: expected [] to have a length of 1 but got +0
- Expected
+ Received
- 1
+ 0
 ❯ src/components/CategoriesManager/ReprocessPanel.test.tsx:110:65
```

## Green

After `ReprocessJobProgress.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/CategoriesManager/ReprocessPanel.test.tsx > ReprocessPanel > resumes a job a model-check refusal stopped, with one Resume 144ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/components/CategoriesManager/ReprocessPanel.test.tsx > ReprocessPanel > resumes a job a model-check refusal stopped, with one Resume 146ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/components/CategoriesManager/ReprocessPanel.test.tsx > ReprocessPanel > resumes a job a model-check refusal stopped, with one Resume 145ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Resumes a job a model-check refusal stopped, with one Resume.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the job's Resume row offers Resume to a resumable job only when it stopped at the ceiling (or was handed back), as before the fix, so a partial job a model-check refusal stopped gets no Resume), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.623.00's (voc-mp-e's fix of voc-lead's must-fix, the one ResumeRow, voc-lead 12-21 09:28) on the working tree with voc-mp-e's fix copied in.
