---
item: 7.588.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureEngineeringObjects.test.tsx::an erasure's voice sessions > reads the count from the job row, absent or malformed reading as 0
digest: a4005d15ed3e3fcf02ff4bd9889313114f917602c93e32eaa44551e47b1921b4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's "Fix it first" (08:51 UTC 12-13), its erasure part (voc-lead's 09:07 (a); TENETS.md D5): with -c voicePersonas=true an erasure reaches the voice sessions' scratch.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureEngineeringObjects.test.tsx -t '^an erasure'"'"'s voice sessions > reads the count from the job row, absent or malformed reading as 0$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The counter is left out of the job schema, so zod strips it.

```diff
diff --git a/voc-datalake/frontend/src/api/sourceProfilesApi.ts b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
--- a/voc-datalake/frontend/src/api/sourceProfilesApi.ts
+++ b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
@@ -293,7 +293,7 @@
   engineering_objects_erased: count,
   /** The owner's "Fix it first" (12-13, TENETS.md D5): the voice sessions whose scratch (evidence and transcript parts,
    *  every version) the erasure deleted, their evidence citing what it erased (lambda/jobs/retention/voice_scratch.py). */
-  voice_sessions_erased: count,
+  // voc-eval break (voice_sessions_erased dropped from the schema)
   engineering_rows_marked: count,
   project_ids_malformed: count,
   unscoped_rows_skipped: count,
```

## Red

```
     × reads the count from the job row, absent or malformed reading as 0 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > reads the count from the job row, absent or malformed reading as 0
AssertionError: expected [ undefined, undefined, undefined ] to strictly equal [ 3, +0, +0 ]
- Expected
+ Received
-   3,
-   0,
-   0,
+   undefined,
+   undefined,
+   undefined,
 ❯ src/components/SourcesManager/erasureEngineeringObjects.test.tsx:51:79
```

The failure is the test's own expectation, shown above.

## Green

After `sourceProfilesApi.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > reads the count from the job row, absent or malformed reading as 0 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > reads the count from the job row, absent or malformed reading as 0 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > reads the count from the job row, absent or malformed reading as 0 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Reads the count from the job row, absent or malformed reading as 0.
- **Real path.** The panel never shows how many voice sessions an erasure deleted.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the counter is left out of the job schema, so zod strips it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
