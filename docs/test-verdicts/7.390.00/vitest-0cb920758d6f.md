---
item: 7.390.00
test: voc-datalake/frontend/src/components/SourcesManager/sourceDraft.test.ts::newIdProblem > refuses each source a job files its records under as a new id, as the API does
digest: c9b954d255e8da7ea1fdddbf44986eb82889e6c7c3ca87ffbb63876d30481dc9
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-e/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.338.00's follow-ups, the three it named: one field name for one action on the platform's records, the other record sources reserved, and the scraper with no name whose URL's host took a reserved id.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/sourceDraft.test.ts -t '^newIdProblem > refuses each source a job files its records under as a new id, as the API does$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the web app's folder of a scratch tree whose `voc-datalake` was made equal to train 15's frozen tip (the `tree` above), recorded at de1b9b9d9.

## Break

The web app reserves only `asks` as a record source again (the base's set).

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/sourceDraft.ts b/voc-datalake/frontend/src/components/SourcesManager/sourceDraft.ts
--- a/voc-datalake/frontend/src/components/SourcesManager/sourceDraft.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/sourceDraft.ts
@@ -119,10 +119,7 @@
  * `RECORD_SOURCE_IDS`, which the API refuses; a profile already saved under one may stay). `feature_requests` and
  * `feedback_form` are not here: they are an app's own source, whose profile an admin saves.
  */
-const RECORD_SOURCE_IDS: ReadonlySet<string> = new Set([
-  'asks', 'participant', 'memory', 'agent_memory_person', 'workspace_projects', 'deployment_projects',
-  'workspace_members', 'prioritization', 'unknown',
-])
+const RECORD_SOURCE_IDS: ReadonlySet<string> = new Set(['asks'])
 
 /** Why a new id cannot be added (a translation key), or null. */
 export function newIdProblem(id: string, draft: readonly DraftProfile[]): string | null {
```

## Red

```
     × refuses each source a job files its records under as a new id, as the API does 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
 FAIL  src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses each source a job files its records under as a new id, as the API does
AssertionError: expected [ null, null, null, null, null, …(3) ] to strictly equal [ …(8) ]
- Expected
+ Received
-   "components:sourcesManager.problems.idReservedRecords",
-   "components:sourcesManager.problems.idReservedRecords",
-   "components:sourcesManager.problems.idReservedRecords",
-   "components:sourcesManager.problems.idReservedRecords",
-   "components:sourcesManager.problems.idReservedRecords",
-   "components:sourcesManager.problems.idReservedRecords",
-   "components:sourcesManager.problems.idReservedRecords",
-   "components:sourcesManager.problems.idReservedRecords",
+   null,
+   null,
+   null,
+   null,
+   null,
+   null,
+   null,
+   null,
 ❯ src/components/SourcesManager/sourceDraft.test.ts:43:8
```

The failure is the test's own expectation, shown above.

## Green

After `sourceDraft.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses each source a job files its records under as a new id, as the API does 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses each source a job files its records under as a new id, as the API does 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses each source a job files its records under as a new id, as the API does 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **Tests the item.** Refuses each source a job files its records under as a new id, as the API does.
- **Real path.** The web app's own draft checks (`src/components/SourcesManager/sourceDraft.ts`) called as the Sources editor calls them; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the web app reserves only `asks` as a record source again (the base's set)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
