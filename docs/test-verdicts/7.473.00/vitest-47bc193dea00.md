---
item: 7.473.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureEmailSenders.test.tsx::the email inbox sender rows of an erasure by email > reads the deleted sender rows' count, absent or malformed reading as 0
digest: fd572fdb5c75e14bb4b13b304ae92b545ef026253eb9f200f72feaf82ab72873
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 5a86bab0d
tree: 627bd96ca9093c6dea643de8662f532c4a137f97
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 1: an erasure by email now reaches the email inbox's per-sender counters, the row 7.447.00 named and left unfixed (TENETS.md D5).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureEmailSenders.test.tsx -t '^the email inbox sender rows of an erasure by email > reads the deleted sender rows'"'"' count, absent or malformed reading as 0$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 30's frozen tip (the `tree` above), with its staged landing fix (tree ad970e4a) overlaid, recorded at 5a86bab0d.

## Break

A missing or malformed count of deleted sender rows reads as 1, not 0.

```diff
diff --git a/voc-datalake/frontend/src/api/sourceProfilesApi.ts b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
--- a/voc-datalake/frontend/src/api/sourceProfilesApi.ts
+++ b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
@@ -273,7 +273,7 @@
   agents_turned_off: count,
   /** 7.473.00: the email inbox's per-sender counter rows of the address an erasure by email deleted (the rows that
    *  existed; lambda/jobs/retention/email_senders.py). */
-  email_sender_rows_deleted: count,
+  email_sender_rows_deleted: z.number().int().nonnegative().catch(1),  // voc-eval break
   engineering_rows_marked: count,
   project_ids_malformed: count,
   unscoped_rows_skipped: count,
```

## Red

```
     × reads the deleted sender rows' count, absent or malformed reading as 0 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/components/SourcesManager/erasureEmailSenders.test.tsx > the email inbox sender rows of an erasure by email > reads the deleted sender rows' count, absent or malformed reading as 0
AssertionError: expected [ 3, 1, 1 ] to strictly equal [ 3, +0, +0 ]
- Expected
+ Received
-   0,
-   0,
+   1,
+   1,
 ❯ src/components/SourcesManager/erasureEmailSenders.test.tsx:34:8
```

The failure is the test's own expectation, shown above.

## Green

After `sourceProfilesApi.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/erasureEmailSenders.test.tsx > the email inbox sender rows of an erasure by email > reads the deleted sender rows' count, absent or malformed reading as 0 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/components/SourcesManager/erasureEmailSenders.test.tsx > the email inbox sender rows of an erasure by email > reads the deleted sender rows' count, absent or malformed reading as 0 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/components/SourcesManager/erasureEmailSenders.test.tsx > the email inbox sender rows of an erasure by email > reads the deleted sender rows' count, absent or malformed reading as 0 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Reads the deleted sender rows' count, absent or malformed reading as 0.
- **Real path.** The erasure panel's own job reader and details (api/sourceProfilesApi.ts, components/SourcesManager/erasureParts.tsx), rendered as the app renders them; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a missing or malformed count of deleted sender rows reads as 1, not 0), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
