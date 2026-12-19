---
item: 7.234.00
test: voc-datalake/frontend/src/api/client.test.ts::the S3 import calls follow the scope they are given (7.86.00) > reads a source's run in the deployment's scope when asked, inside a workspace too
digest: ae9923929a8fd76ad3c14d983bda456348c4fe29c2723044fa4156fc17bf5d51
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A connector run is said to have started only once its run record is written: `POST /sources/{source}/run` writes the `SOURCE_RUN#` row first and, when it cannot (no aggregates table, or the write fails), answers a 500 saying the run was not started and invokes nothing; the approval card reads the run's row back where it was started and says "Started" only when it is there.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/client.test.ts -t '^the S3 import calls follow the scope they are given \(7\.86\.00\) > reads a source'"'"'s run in the deployment'"'"'s scope when asked, inside a workspace too$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f89cd5cd8, the carry's base.

## Break

GetSourceRunStatus ignores the scope it is given.

```diff
diff --git a/voc-datalake/frontend/src/api/client.ts b/voc-datalake/frontend/src/api/client.ts
--- a/voc-datalake/frontend/src/api/client.ts
+++ b/voc-datalake/frontend/src/api/client.ts
@@ -367,7 +367,7 @@
       completed_at?: string;
       items_found?: number;
       errors?: string[]
-    }>(`/sources/status?${query}`, { method: 'GET' }, scope)
+    }>(`/sources/status?${query}`)
   },
 
   // App Config CRUD (multi-instance plugins like iOS/Android app reviews)
```

## Red

```
     × reads a source's run in the deployment's scope when asked, inside a workspace too 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 186 skipped (187)
 FAIL  src/api/client.test.ts > the S3 import calls follow the scope they are given (7.86.00) > reads a source's run in the deployment's scope when asked, inside a workspace too
AssertionError: expected 'ws_01JCACME0000000000000000A1' to be undefined
- Expected:
+ Received:
 ❯ src/api/client.test.ts:457:39
```

## Green

After `client.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/api/client.test.ts > the S3 import calls follow the scope they are given (7.86.00) > reads a source's run in the deployment's scope when asked, inside a workspace too 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 186 skipped (187)
```

```
 ✓ src/api/client.test.ts > the S3 import calls follow the scope they are given (7.86.00) > reads a source's run in the deployment's scope when asked, inside a workspace too 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 186 skipped (187)
```

```
 ✓ src/api/client.test.ts > the S3 import calls follow the scope they are given (7.86.00) > reads a source's run in the deployment's scope when asked, inside a workspace too 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 186 skipped (187)
```

## Reasons

- **Tests the item.** Reads a source's run in the deployment's scope when asked, inside a workspace too.
- **Real path.** The real approval card (`renderApprovalCard` over the plan executors) and the real `api` client, with the app's own English strings; only `fetchApi`'s routes (and, for the read-back, `api.getSourceRunStatus`) are stubs answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (getSourceRunStatus ignores the scope it is given), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 53 (at 76fb3cb56): 7.569.00 (slice E) edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
