---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page
digest: d41a37433630df7a402f51cf951b522ddddb768c0f711575af3ddb6166932531
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a21d6448c
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Recorded() no longer renews the hold before each records Query page (nor before the end-of-pages answer), so only the Scan page renews it. (Refitted on the carried tree: The records loop became an explicit iter/next loop in recorded() that renews before each page and once more before the end; the pre-judge broke the same rule before the line moved.) In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_verify.py b/voc-datalake/scripts/workspaces/migration_verify.py
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -124,7 +124,7 @@
         return False
     pages = iter(store.records(ws, f"{key['sk']}#digests#"))
     while True:
-        if not renew():   # before each page is fetched (the Query runs as the next page is asked for)
+        if False:  # voc-eval2 break
             raise LockLost
         page = next(pages, None)
         if page is None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_rows.py F          [100%]
voc-datalake/lambda/shared/test/test_migration_verify_rows.py:90: in test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page
E   assert [1] == [1, 1, 1]
E     
E     Right contains 2 more items, first extra item: 1
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `migration_verify.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_rows.py .          [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_rows.py .          [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_rows.py .          [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (recorded() no longer renews the hold before each records Query page (nor before the end-of-pages answer), so only the Scan page renews it. (Refitted on the carried tree: The records loop became an explicit iter/next loop in recorded() that renews before each page and once more before the end; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert renewals == [1, 1, 1] fails with [1] (only the Scan page renewed)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
