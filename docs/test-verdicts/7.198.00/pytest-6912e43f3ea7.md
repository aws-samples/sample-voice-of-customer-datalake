---
item: 7.198.00
test: voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_an_admin_is_decided_without_roles_but_reads_meta_once_for_its_existence
digest: ba0741dc8b0ec293f70f64ddc3799768958537b2a0d8e74b9d7454e22098d907
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The cause-level fix: the project gate (shared/project_gate.py `require_project_level`) reads a project's META for a deployment admin too, so a missing or deleted project is everyone's 404 on every gated route, not only the projects API's; the project's own delete still reaches a delete that began and stopped, and the clean-up routes (closing a deleted project's vote, deleting a board row whose project is gone) keep the admin's pass without a read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_an_admin_is_decided_without_roles_but_reads_meta_once_for_its_existence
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestRequireProjectLevel.test_an_admin_is_decided_without_roles_but_reads_meta_once_for_its_existence _
voc-datalake/lambda/shared/test/test_project_gate.py:119: in test_an_admin_is_decided_without_roles_but_reads_meta_once_for_its_existence
    read.assert_called_once_with()
E   AssertionError: Expected 'mock' to be called once. Called 0 times.
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_project_gate.py::TestRequireProjectLevel::test_an_admin_is_decided_without_roles_but_reads_meta_once_for_its_existence
============================== 1 failed in 0.32s ===============================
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

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_project_gate.py .                   [100%]

============================== 1 passed in 0.30s ===============================
```

## Reasons

- **Tests the item.** A deployment admin is decided as admin without any role read, and META is read exactly once, for the project's existence.
- **Real path.** The real gate function over a recording META reader, as its routes call it.
- **Not a tautology.** The expected statuses, messages and read counts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the check not made, META is not read (line 118).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/101 on voc-lead's carry of 7.160.00 as 7.198.00 (tree 35dc5853, at 7c537f179; 7.160.00 renumbered 7.198.00): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
