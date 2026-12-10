---
item: 7.532.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_refused_judgement_is_judged_again_by_the_next_run_once_its_cause_is_gone
digest: 12b40d29140ff3ca15bf18a5e0d1e5a792bf230ae9cf1907af8b88945ddf7da0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: 90e5b3a68
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, M3's delta-gone step (7.563.00, landed as 7.532.00; voc-lead's 23:19 (3), kind fix proposed): the pins rule no longer depends
on the copy steps' order (a gone pin form is kept while the deployment still holds its pins, not only default's copy of
them); a judging walk's refused verdict is judged again by the next run once its cause is gone, instead of keeping every
rerun of its freeze stopped; a deleted form's copy leaves no routing row.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_refused_judgement_is_judged_again_by_the_next_run_once_its_cause_is_gone
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A refused judging walk keeps its done checkpoints (no reset to their start), so every rerun of the freeze refuses on the counts it kept.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3906,9 +3906,7 @@
     read = sum(state['read'] for state in states)
     verdict = gone_verdict(gone)
     if verdict:
-        judged = {'read': read, 'pages': pages, JUDGED: verdict['reason'], 'gone': verdict['gone']}
-        stopped = _judged_again_next_run(store, ws, holder, report, now, lock, judged)
-        return stopped or report(m1.REFUSED, workspace_id=ws, read=read, pages=pages, **verdict, **lock.shown())
+        return report(m1.REFUSED, workspace_id=ws, read=read, pages=pages, **verdict, **lock.shown())  # voc-eval break
     if not gone:
         return report(m1.READY, outcome=CHECKED, workspace_id=ws, read=read, pages=pages, **lock.shown())
     return _apply_gone(store, ws, holder, report, now, (max_pages, pages, read), lock)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:596: in test_a_refused_judgement_is_judged_again_by_the_next_run_once_its_cause_is_gone
E   AssertionError: assert ('refused', None) == ('ready', 'checked')
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_refused_judgement_is_judged_again_by_the_next_run_once_its_cause_is_gone
========================= 1 failed, 1 warning in 1.07s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.12s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.14s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: a refused judgement is judged again by the next run once its cause is gone.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, its checkpoints, `gone_verdict` and the pins rule) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the fix reverted (the break above), the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.532.00, for its own evaluator, voc-eval2, whose session was not on this train: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer ends the test at its own assertion (9 hunks). The Break is that rule broken at its current place so that it does; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 42 (at 90e5b3a68) as 7.532.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
