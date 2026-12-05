---
item: 7.332.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureParts.test.tsx::ErasureWaitingNote > says a running job waits for the migration, so it never reads as stopped
digest: 5508aa2a7e210df02d142c6a713d81a420c333d432b660b8b4e738cc29e5f6bf
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-d/author
sha: 29c662199
tree: 2ae020b581597f70d5f364f58e975c67e74fa81d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration lock's two follow-ups: a running erasure waiting for the migration lock says so in the erasure panel, beside its progress, so it never reads as stopped (the job view carries its row's `waiting_for`); a daily retention window starting makes a single try for the lock and no sleep, and skips when it is held.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureParts.test.tsx -t '^ErasureWaitingNote > says a running job waits for the migration, so it never reads as stopped$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the train's tip (the `tree` above). The author's tree was not edited. Recorded at 29c662199, the train's tip.

## Break

The note is shown for every job but a running one.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
@@ -73,7 +73,7 @@
  *  said beside its progress, so it never reads as a job that stopped. Nothing for any other job. */
 export function ErasureWaitingNote({ job }: Readonly<{ job: ErasureJob }>) {
   const { t } = useTranslation('components')
-  if (job.status !== 'running' || job.waiting_for !== 'migration_lock') return null
+  if (job.status === 'running' || job.waiting_for !== 'migration_lock') return null
   return <span className="text-muted">{t('erasure.waitingForMigration')}</span>
 }
 
```

## Red

```
     × says a running job waits for the migration, so it never reads as stopped 21ms
 Test Files  1 failed (1)
      Tests  1 failed | 28 skipped (29)
 FAIL  src/components/SourcesManager/erasureParts.test.tsx > ErasureWaitingNote > says a running job waits for the migration, so it never reads as stopped
TestingLibraryElementError: Unable to find an element with the text: Waiting while the move into the default workspace finishes a step. The erasure goes on by itself.. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ Object.getElementError node_modules/@testing-library/dom/dist/config.js:37:19
 ❯ src/components/SourcesManager/erasureParts.test.tsx:31:19
```

The failure is the test's own expectation, shown above.

## Green

After `erasureParts.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/erasureParts.test.tsx > ErasureWaitingNote > says a running job waits for the migration, so it never reads as stopped 20ms
 Test Files  1 passed (1)
      Tests  1 passed | 28 skipped (29)
```

```
 ✓ src/components/SourcesManager/erasureParts.test.tsx > ErasureWaitingNote > says a running job waits for the migration, so it never reads as stopped 20ms
 Test Files  1 passed (1)
      Tests  1 passed | 28 skipped (29)
```

```
 ✓ src/components/SourcesManager/erasureParts.test.tsx > ErasureWaitingNote > says a running job waits for the migration, so it never reads as stopped 20ms
 Test Files  1 passed (1)
      Tests  1 passed | 28 skipped (29)
```

## Reasons

- **Tests the item.** Says a running job waits for the migration, so it never reads as stopped.
- **Real path.** The real erasure panel's parts (`erasureParts.tsx` `ErasureWaitingNote`) rendered with the suite's i18n; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the note is shown for every job but a running one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
