---
item: 7.296.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_prd_only_b_holds_is_refused_in_a_as_one_that_exists_nowhere
digest: 000fe1dc34ed118c1d2118ccffe175883c9db83ecccf4383cb13854a59ac2851
verdict: ACCEPT
evaluator: voc-eval/225
author: voc-mp-h/author
sha: dd26f0997
tree: 65319a228d7b03d2917e76c9ae9bd02d8ce6e3ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Validate step takes its workspace (3h-S3c, its last part on the projects; behind 7.294.00's projects' switch): in a workspace its block, PRDs, personas and documents are the workspace's (a PRD only another workspace holds answers as one that exists nowhere), its jobs run and save in the workspace, the caller's category scope is read against the workspace's categories and restricted sources, and a block naming a pin form is refused by name until the prototypes move (3h-S7).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_prd_only_b_holds_is_refused_in_a_as_one_that_exists_nowhere
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5ab4a9878, the carry's base.

## Break

A named PRD is not looked up before the criteria job starts (any id is taken).

```diff
diff --git a/voc-datalake/lambda/shared/project_validation_routes.py b/voc-datalake/lambda/shared/project_validation_routes.py
--- a/voc-datalake/lambda/shared/project_validation_routes.py
+++ b/voc-datalake/lambda/shared/project_validation_routes.py
@@ -273,7 +273,7 @@
     if prd_id is not None:
         if not isinstance(prd_id, str):
             raise ValidationError('prd_document_id must be a document id')
-        _row(table, project_id, f'PRD#{prd_id}', 'PRD not found', workspace=workspace)
+        pass
     else:
         prd_id = _newest(_rows(table, project_id, workspace=workspace), 'PRD#')
     if not prd_id:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:193: in test_a_prd_only_b_holds_is_refused_in_a_as_one_that_exists_nowhere
E   AssertionError: assert (202, (202, {...: 'pending'})) == (404, (202, {...: 'pending'}))
E     
E     At index 0 diff: 202 != 404
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_prd_only_b_holds_is_refused_in_a_as_one_that_exists_nowhere
========================= 1 failed, 1 warning in 1.07s =========================
```

## Green

After `project_validation_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A prd only b holds is refused in a as one that exists nowhere.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) and its assist worker (`assist_jobs.run` over `ASSIST_WORK`), with the real voice and Validate routes, stores and jobs, over the suite's moto world; the model calls and the relay's stop are the suite's stubs; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows and scopes are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a named PRD is not looked up before the criteria job starts (any id is taken)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/222 on voc-lead's carry of voc-mp-h's 3h-S3c slices as 7.296.00 (tree 1b1d6f80, at 5ab4a9878), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 7074298d, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 65319a22, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
