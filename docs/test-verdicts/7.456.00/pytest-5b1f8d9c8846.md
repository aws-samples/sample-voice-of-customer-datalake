---
item: 7.456.00
test: voc-datalake/lambda/shared/test/test_category_access_workspace.py::test_the_deployments_restriction_does_not_reach_a_workspace
digest: df0a1d625b5c6b243e9a47f08bb284e95350e6daa7a10b5d95875b9f6919d795
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A person's category access is each workspace's own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_category_access_workspace.py::test_the_deployments_restriction_does_not_reach_a_workspace
```

## Break

In `voc-datalake/lambda/shared/category_gate.py`, `row = read_access_row(aggregates_table, caller.subject, workspace=workspace)` became `row = read_access_row(aggregates_table, caller.subject, workspace=workspace) or read_access_row(aggregates_table, caller.subject, workspace=None)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/category_gate.py b/voc-datalake/lambda/shared/category_gate.py
index 005c095a3..de0ed67f2 100644
--- a/voc-datalake/lambda/shared/category_gate.py
+++ b/voc-datalake/lambda/shared/category_gate.py
@@ -104,7 +104,7 @@ def scope_for_caller(caller: Caller, aggregates_table: Any, *, workspace: Worksp
     if aggregates_table is None:
         # Fail closed: an unconfigured deployment cannot prove the row is absent.
         raise ServiceError('Could not verify category access. Please retry.')
-    row = read_access_row(aggregates_table, caller.subject, workspace=workspace)
+    row = read_access_row(aggregates_table, caller.subject, workspace=workspace) or read_access_row(aggregates_table, caller.subject, workspace=None)  # voc-eval3 break
     # The categories config (cached up to 5 min by shared.api) is read only when
     # owner grants can matter, so an owner change reaches readers within that TTL.
     config = (
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_________ test_the_deployments_restriction_does_not_reach_a_workspace __________
voc-datalake/lambda/shared/test/test_category_access_workspace.py:48: in test_the_deployments_restriction_does_not_reach_a_workspace
    assert _scope(table, A) == ca.UNRESTRICTED
E   AssertionError: assert CategoryScope...y=frozenset()) == CategoryScope...y=frozenset())
E     
E     Omitting 2 identical items, use -vv to show
E     Differing attributes:
E     ['all', 'categories', 'categories_all']
E     
E     Drill down into differing attribute all:
E       all: False != True...
E     
E     ...Full output truncated, use '-vv' to show

FAILED voc-datalake/lambda/shared/test/test_category_access_workspace.py::test_the_deployments_restriction_does_not_reach_a_workspace
========================= 1 failed, 20 passed in 6.98s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_category_access_workspace.py .      [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_category_access_workspace.py .      [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_category_access_workspace.py .      [100%]

============================== 1 passed in 0.45s ===============================
```

## Reasons

The twin row: the deployment restricts the person to one category, A has no row for them: in A they see every category (choice (a)), while a request naming no workspace still sees the deployment's restriction. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
