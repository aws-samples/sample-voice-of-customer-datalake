---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page
digest: 5d5c03b0ba98ae5d4c414490446faa3f98dacb3a86b3b11c7540a9f9ec1261bc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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

recorded() no longer renews the hold before each records Query page (nor before the end-of-pages answer), so only the Scan page renews it. (Refitted on the carried tree: The records loop became an explicit iter/next loop in recorded() that renews before each page and once more before the end; the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -127,2 +127,2 @@
-        if not renew():   # before each page is fetched (the Query runs as the next page is asked for)
-            raise LockLost
+        if False:  # voc-eval2 break
+            raise LockLost
```

## Red

```
_ test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page __
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py:101: in test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page
    assert renewals == [1, 1, 1]   # before the records' one Query page, before asking for a next, then the Scan page
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert [1] == [1, 1, 1]
E     
E     Right contains 2 more items, first extra item: 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page
============================== 1 failed in 1.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.18s ===============================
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
