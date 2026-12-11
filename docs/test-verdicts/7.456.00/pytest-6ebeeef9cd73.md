---
item: 7.456.00
test: voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_workspace_admin_sets_a_members_access_in_that_workspace_only
digest: 02611d904c9fd26fc120f5942ef3bfd7d624fbfffdb8a093643bab3acd0b8b25
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k
sha: 688a5a0a4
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

A person's category access is each workspace's own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_workspace_admin_sets_a_members_access_in_that_workspace_only
```

## Break

In `voc-datalake/lambda/shared/category_access.py`, `return {'pk': scoped_pk(workspace, ACCESS_PK), 'sk': f'{ACCESS_SK_PREFIX}{subject}'}` became `return {'pk': ACCESS_PK, 'sk': f'{ACCESS_SK_PREFIX}{subject}'}  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/category_access.py b/voc-datalake/lambda/shared/category_access.py
--- a/voc-datalake/lambda/shared/category_access.py
+++ b/voc-datalake/lambda/shared/category_access.py
@@ -51,7 +51,7 @@
     workspace, that workspace's own (``WS#{ws}#CATEGORY_ACCESS``, shared/scoped_keys.py ``scoped_pk``). A workspace
     reads only its own row, never the deployment's: no row there means every category (the owner's 2026-12-07
     choice (a), docs/multi-workspace.md "Category access per workspace")."""
-    return {'pk': scoped_pk(workspace, ACCESS_PK), 'sk': f'{ACCESS_SK_PREFIX}{subject}'}
+    return {'pk': ACCESS_PK, 'sk': f'{ACCESS_SK_PREFIX}{subject}'}  # voc-eval3 break
 
 
 @dataclass(frozen=True)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_users_category_access_workspace.py F   [100%]
voc-datalake/lambda/api/test/test_users_category_access_workspace.py:64: in test_a_workspace_admin_sets_a_members_access_in_that_workspace_only
E   AssertionError: assert 'Item' not in {'Item': {'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren', 'categories': ['returns'], 'updated_by': 'sub-ada', ...}, 'Re...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}
E    +  where {'Item': {'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren', 'categories': ['returns'], 'updated_by': 'sub-ada', ...}, 'Re...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren'})
E    +    where get_item = dynamodb.Table(name='aggregates').get_item
E    +    and   {'pk': 'CATEGORY_ACCESS', 'sk': 'USER#sub-ren'} = access_key('sub-ren')
FAILED voc-datalake/lambda/api/test/test_users_category_access_workspace.py::test_a_workspace_admin_sets_a_members_access_in_that_workspace_only
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `category_access.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_users_category_access_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_workspace_admin_sets_a_members_access_in_that_workspace_only`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.456.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
