---
item: 7.421.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_on_a_rerun_stops_the_page_after_the_object_it_found_already
digest: 367ab5abfa8b92c2dc677d1ef91f9d1ac4107e2c49b512726906ede02c6fc59b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 23b785e67
tree: 233b7549ce130b65ed7dd0f9da60009b6e46abe7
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
@@ -1994,8 +1994,10 @@
     before each write (the engine's ``renew``) and after each object, written or found ``already`` (a rerun's compare
     reads the source and the copy whole), so the last renewal comes before the rows: a hold lost stops the page there
     (``migration_lock``), its rows unwritten and every copy so far reachable by the prefix sweep."""
-    for move in dict.fromkeys(moves):
+    unique = list(dict.fromkeys(moves))
+    for move in unique:
         _count_object(counts, *store.copy_row_object(ws, move, key, renew))
+    if unique:
         renew()
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:523: in test_a_hold_lost_on_a_rerun_stops_the_page_after_the_object_it_found_already
E   AssertionError: assert 4 == 1
E    +  where 4 = len([Move(source='avatars/per_1/0123456789abcdef01234567.jpeg', target='ws/ws_01M986022S71W4K27PC5PYZRX5/avatars/per_1/012...totypes/proj_1/doc_2.html', target='ws/ws_01M986022S71W4K27PC5PYZRX5/prototypes/proj_1/doc_2.html', family='projects')])
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_hold_lost_on_a_rerun_stops_the_page_after_the_object_it_found_already
========================= 1 failed, 1 warning in 0.96s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 0.91s =========================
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
