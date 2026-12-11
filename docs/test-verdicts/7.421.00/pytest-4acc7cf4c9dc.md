---
item: 7.421.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_rerun_renews_the_hold_after_each_object_it_finds_already
digest: b6dc60059d8292c1d38f300bd38a3850736122e28715fed78298cc78433dcb26
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The follow-ups train 18's reviews left the voc-projects wave (7.408.00 to 7.412.00): the M3 and flip preconditions named, one hold renewal made true, 7.412.00's two tests made registrable, and the wa…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_rerun_renews_the_hold_after_each_object_it_finds_already
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 20's frozen tip with its two staged landing fixes (voc-mp-c's rerun assert and voice assert), on Python 3.15.2. The author's tree was not edited. Recorded at 23b785e67, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

The row objects' hold is renewed once after the last object again (the code before 7.421.00), not after each object written or found already.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2930,8 +2930,10 @@
     ``If-Match`` on the copy compared; ``objects_recopied``) before its rows, so a row put again never names the old
     copy; a copy changed since it was compared stops the page (``object_differs``)."""
     copy = store.recopy_row_object if store.delta else store.copy_row_object
-    for move in dict.fromkeys(moves):
+    unique = list(dict.fromkeys(moves))
+    for move in unique:
         _count_object(counts, *copy(ws, move, key, renew))
+    if unique:
         renew()
 
 
```

## Red

```
_______ test_a_rerun_renews_the_hold_after_each_object_it_finds_already ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:547: in test_a_rerun_renews_the_hold_after_each_object_it_finds_already
    assert asked == [HOLDER] * 6  # the page's two, one after each object, none before an object write (none made)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert ['migration-m...on-m2-obj123'] == ['migration-m...on-m2-obj123']
E     
E     Right contains 3 more items, first extra item: 'migration-m2-obj123'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_rerun_renews_the_hold_after_each_object_it_finds_already
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_rerun_renews_the_hold_after_each_object_it_finds_already
============================== 1 passed in 1.31s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **Tests the item.** A rerun renews the hold after each object it finds already.
- **Real path.** The real operator step (`migrate_copy.py`'s projects step, `migration_projects.py`, the row-object path) against moto; only the hold's renewal and the object copy are wrapped to count calls, both still calling the real ones.
- **Not a tautology.** The expected counts, keys and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the row objects' hold is renewed once after the last object again (the code before 7.421.00), not after each object written or found already), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 20 as 7.421.00 (at 23b785e67, tree 233b7549), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.421.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.421.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.421.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.421.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.421.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
