---
item: 7.421.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_on_a_rerun_stops_the_page_after_the_object_it_found_already
digest: 5a33eb52188163ec287c26583a8769ab59b029da2b299463a5ca94f5aa0492b8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_on_a_rerun_stops_the_page_after_the_object_it_found_already
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 20's frozen tip with its two staged landing fixes (voc-mp-c's rerun assert and voice assert), on Python 3.15.2. The author's tree was not edited. Recorded at 23b785e67, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

The row objects' hold is renewed once after the last object again (the code before 7.421.00), not after each object written or found already.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2148,8 +2148,10 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:560: in test_a_hold_lost_on_a_rerun_stops_the_page_after_the_object_it_found_already
E   AssertionError: assert 4 == 1
E    +  where 4 = len([Move(source='avatars/per_1/0123456789abcdef01234567.jpeg', target='ws/ws_01M9ARCS6H8D4892BK3JQXZTBY/avatars/per_1/012...totypes/proj_1/doc_2.html', target='ws/ws_01M9ARCS6H8D4892BK3JQXZTBY/prototypes/proj_1/doc_2.html', family='projects')])
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_on_a_rerun_stops_the_page_after_the_object_it_found_already
========================= 1 failed, 1 warning in 1.15s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.12s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.06s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A hold lost on a rerun stops the page after the object it found already.
- **Real path.** The real operator step (`migrate_copy.py`'s projects step, `migration_projects.py`, the row-object path) against moto; only the hold's renewal and the object copy are wrapped to count calls, both still calling the real ones.
- **Not a tautology.** The expected counts, keys and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the row objects' hold is renewed once after the last object again (the code before 7.421.00), not after each object written or found already), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 20 as 7.421.00 (at 23b785e67, tree 233b7549), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Judged** by voc-eval/248 on voc-lead's train 20 as 7.421.00 (at 23b785e67, tree 233b7549), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.421.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.421.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.421.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
