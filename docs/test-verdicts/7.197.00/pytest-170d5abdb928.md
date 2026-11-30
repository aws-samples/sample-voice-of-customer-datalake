---
item: 7.197.00
test: voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_live_projects_route_reads_meta_once_for_an_admin_as_for_an_owner[deployment-admin]
digest: 9b225089479bb4d05b4f9498c4e745f8bf460a0920a2259a54c0896cf76a28a4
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

A fix (P3, from a live check): a deleted or never-made project answers the deployment's admins the same 404 as everyone else on every `/projects/{id}/…` route (the projects API's middleware reads the project's META for them too); the project's own `DELETE` still reaches a delete that began and stopped, so its retry finishes it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_live_projects_route_reads_meta_once_for_an_admin_as_for_an_owner[deployment-admin]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

The gate no longer checks a deployment admin's project (`_require_live_for_admin` not called).

```diff
diff --git a/voc-datalake/lambda/shared/project_gate.py b/voc-datalake/lambda/shared/project_gate.py
--- a/voc-datalake/lambda/shared/project_gate.py
+++ b/voc-datalake/lambda/shared/project_gate.py
@@ -123,8 +123,6 @@
     project_access.require_membership(caller, workspace=workspace, membership=membership)
     if membership is None:
         if caller.is_admin:
-            if not for_cleanup:
-                _require_live_for_admin(read_meta, missing_message, reach_a_stopped_delete=reach_a_stopped_delete)
             return ProjectAccess(role=project_access.ROLE_ADMIN)
     elif not project_access.workspace_admits(caller, membership):
         raise NotFoundError(missing_message)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py F         [100%]
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py:89: in test_a_live_projects_route_reads_meta_once_for_an_admin_as_for_an_owner
E   AssertionError: assert 0 == 1
E    +  where 0 = <MagicMock name='_gate_meta' id='280787307236384'>.call_count
FAILED voc-datalake/lambda/api/test/test_admin_deleted_project_404.py::test_a_live_projects_route_reads_meta_once_for_an_admin_as_for_an_owner[deployment-admin]
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `project_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_admin_deleted_project_404.py .         [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** On a live project a deployment admin's route must read META exactly once, as an owner's does.
- **Real path.** The projects API's handler runs end to end through its access middleware and the project gate over the suite's moto table, the store edge, as a deployment admin (and an owner where the test compares them).
- **Not a tautology.** The expected statuses, bodies and counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the check not made, the admin's route reads META no times (line 89).
- **Stable.** Green 3/3 after the restore (and its file, 24 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/100 on voc-lead's carry of 7.150.00 as 7.197.00 (tree e7556987, at 0974c6d95): the same behaviour break, on the carried projects_handler.py; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/101 on voc-lead's carry of 7.160.00 as 7.198.00 (tree 35dc5853, at 7c537f179; 7.160.00 moves the admin's existence check from the projects API's middleware into the project gate, so this test's digest moved): the same rule broken where it now lives; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
