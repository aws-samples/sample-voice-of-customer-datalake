---
item: 7.199.00
test: voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_the_owners_delete_never_reaches_a_finished_delete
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_the_owners_delete_never_reaches_a_finished_delete
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

The gate's non-admin path gives the reach to the owner too (a tombstone passes when the reach is asked). A guard: green before this release.

```diff
diff --git a/voc-datalake/lambda/shared/project_gate.py b/voc-datalake/lambda/shared/project_gate.py
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -129,7 +129,7 @@
     elif not project_access.workspace_admits(caller, membership):
         raise NotFoundError(missing_message)
     meta = read_meta()
-    if not meta or is_project_tombstone(meta):
+    if not meta or (is_project_tombstone(meta) and not reach_a_stopped_delete):
         raise NotFoundError(missing_message)
     access = project_access.resolve_access(meta, caller, workspace=workspace, membership=membership)
     if not access.can_view:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py F                   [100%]
voc-datalake/lambda/shared/test/test_project_gate.py:162: in test_the_owners_delete_never_reaches_a_finished_delete
E   Failed: DID NOT RAISE NotFoundError
FAILED voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_the_owners_delete_never_reaches_a_finished_delete
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `project_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only a deployment admin's delete reaches a finished delete: the owner's is the 404, the reach asked or not.
- **Real path.** The real gate function over a recording META reader, as its routes call it.
- **Not a tautology.** The expected rows, actors, reasons, statuses and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With the owner given the reach, the gate does not raise the 404 (line 162).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/60, tree b1f7162f: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/project_gate.py) red at line 162, green 3/3 (0.30, 0.36, 0.30 s).
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
