---
item: 7.199.00
test: voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_a_finished_delete_is_the_404_for_an_admin_on_every_other_caller[manage]
digest: 86a6d0cabe35cee2ff0ea73322b6163e063d1badc843e6f0258f7b06515ea386
verdict: ACCEPT
evaluator: voc-eval/102
author: voc-mp-d/author
sha: 747e4d4af
tree: cfad9b02cbae661eae4c82d54ae160e63d4ab803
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py F                   [100%]
voc-datalake/lambda/shared/test/test_project_gate.py:155: in test_a_finished_delete_is_the_404_for_an_admin_on_every_other_caller
E   Failed: DID NOT RAISE NotFoundError
FAILED voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_a_finished_delete_is_the_404_for_an_admin_on_every_other_caller[manage]
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `project_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A finished delete is the 404 for a deployment admin on every other gate caller.
- **Real path.** The real gate function over a recording META reader, as its routes call it.
- **Not a tautology.** The expected rows, actors, reasons, statuses and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the reach given to all, the gate lets the manage call through (line 155).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/60, tree b1f7162f: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/project_gate.py) red at line 155, green 3/3 (0.29, 0.29, 0.30 s).
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
