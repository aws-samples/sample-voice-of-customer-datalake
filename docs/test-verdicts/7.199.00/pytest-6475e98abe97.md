---
item: 7.199.00
test: voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_a_finished_delete_is_the_404_for_an_admin_on_every_other_caller[manage]
digest: 1bb353c015da1fe8c3e9c5b51b07fd5a4391e5db17c20e9aa52e411a6f039ef0
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

A project's delete writes its one `AUDIT#delete` row (`project#<id>`, `record_delete_once`) at the decision, right after the fence and before any sweep, so a delete that cannot write it deletes nothing and one that stops later keeps the first actor. A deployment admin's retry of a finished delete with no row writes only that row, labelled late (`deleted_at` the META's in UTC, `recorded_at` the retry's, the retrying admin the actor); with the row there it writes nothing and the route answers 404. An older `<iso>#<uuid>` row is found in a window around the META's `deleted_at`. No other route, nor the owner, reaches a finished delete.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_a_finished_delete_is_the_404_for_an_admin_on_every_other_caller[manage]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

The gate lets every caller of a deployment admin through to a tombstone (the reach given to every route). A guard: green before this release.

```diff
diff --git a/voc-datalake/lambda/shared/project_gate.py b/voc-datalake/lambda/shared/project_gate.py
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -87,7 +87,7 @@
     meta = read_meta()
     if not meta:
         raise NotFoundError(missing_message)
-    if not reach_a_stopped_delete and is_project_tombstone(meta):
+    if False:
         raise NotFoundError(missing_message)
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestRequireProjectLevel.test_a_finished_delete_is_the_404_for_an_admin_on_every_other_caller[manage] _
voc-datalake/lambda/shared/test/test_project_gate.py:156: in test_a_finished_delete_is_the_404_for_an_admin_on_every_other_caller
    with pytest.raises(NotFoundError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotFoundError
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_a_finished_delete_is_the_404_for_an_admin_on_every_other_caller[manage]
============================== 1 failed in 0.37s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** A finished delete is the 404 for a deployment admin on every other gate caller.
- **Real path.** The real gate function over a recording META reader, as its routes call it.
- **Not a tautology.** The expected rows, actors, reasons, statuses and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the reach given to all, the gate lets the manage call through (line 155).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/60, tree b1f7162f: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/project_gate.py) red at line 155, green 3/3 (0.29, 0.29, 0.30 s).
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
