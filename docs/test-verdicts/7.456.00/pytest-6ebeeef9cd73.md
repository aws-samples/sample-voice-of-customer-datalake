---
item: 7.456.00
test: voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_workspace_admin_sets_a_members_access_in_that_workspace_only
digest: 5ffba47c6df3841c51aea29f988c8e2ab38a06486e27603fdd781460032e8f7d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_workspace_admin_sets_a_members_access_in_that_workspace_only
```

## Break

In `voc-datalake/lambda/shared/category_access.py`, `return {'pk': scoped_pk(workspace, ACCESS_PK), 'sk': f'{ACCESS_SK_PREFIX}{subject}'}` became `return {'pk': ACCESS_PK, 'sk': f'{ACCESS_SK_PREFIX}{subject}'}  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/category_access.py b/voc-datalake/lambda/shared/category_access.py
index 632482c0e..4a6ef24ef 100644
--- a/voc-datalake/lambda/shared/category_access.py
+++ b/voc-datalake/lambda/shared/category_access.py
@@ -51,7 +51,7 @@ def access_key(subject: str, *, workspace: WorkspaceScope | None = None) -> dict
     workspace, that workspace's own (``WS#{ws}#CATEGORY_ACCESS``, shared/scoped_keys.py ``scoped_pk``). A workspace
     reads only its own row, never the deployment's: no row there means every category (the owner's 2026-12-07
     choice (a), docs/multi-workspace.md "Category access per workspace")."""
-    return {'pk': scoped_pk(workspace, ACCESS_PK), 'sk': f'{ACCESS_SK_PREFIX}{subject}'}
+    return {'pk': ACCESS_PK, 'sk': f'{ACCESS_SK_PREFIX}{subject}'}  # voc-eval3 break
 
 
 @dataclass(frozen=True)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_workspace_admin_sets_a_members_access_in_that_workspace_only ______
voc-datalake/lambda/api/test/test_users_category_access_workspace.py:64: in test_a_workspace_admin_sets_a_members_access_in_that_workspace_only
    assert 'Item' not in world.get_item(Key=access_key(REN))  # the deployment's row untouched
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'Item' not in {'Item': {'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren', 'categories': ['returns'], 'updated_by': 'sub-ada', ...}, 'Re...e, 08 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}
E    +  where {'Item': {'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren', 'categories': ['returns'], 'updated_by': 'sub-ada', ...}, 'Re...e, 08 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren'})
E    +    where get_item = dynamodb.Table(name='aggregates').get_item
E    +    and   {'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren'} = access_key('sub-ren')

FAILED voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_workspace_admin_sets_a_members_access_in_that_workspace_only
========================= 8 failed, 13 passed in 7.59s =========================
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

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]

============================== 1 passed in 0.60s ===============================
```

## Reasons

`test_a_workspace_admin_sets_a_members_access_in_that_workspace_only`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
