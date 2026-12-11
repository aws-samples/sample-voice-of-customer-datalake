---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_registration_writes_only_what_is_missing[both-new]
digest: ec5707a90a8af1d96decc566f9759332cd7fdd97c1f571a246b2dbb207803163
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the projects (the voc-projects wave, P1): each project's rows, its document versions, its comment threads and the two registries into default, and a project's links in voc-participant…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_registration_writes_only_what_is_missing[both-new]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_projects.py`, `return True` became `return False`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -341,7 +341,7 @@
     anything was written. Refused (``claimed_elsewhere``) when the claim names another workspace, (``registry_differs``)
     when default's key holds another row; both are put together when neither exists, else what is missing alone."""
     if writes.put_together(copy, project, at):
-        return True
+        return False
     claim = writes.claim_of(project)
     if claim is not None and claim != ws:
         raise Refused(CLAIMED_ELSEWHERE)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:451: in test_a_projects_registration_writes_only_what_is_missing
E   AssertionError: assert False is True
E    +  where False = <function register_project at 0xf3e46b6e66c0>({'pk': 'WS#ws_x#PROJECT_IDS', 'sk': 'proj_1', 'created_at': '2025-01-02T09:00:00+00:00'}, 'proj_1', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', '2025-01-02T09:00:00+00:00', RegistryWrites(put_together=<function <lambda> at 0xf3e46c106770>, claim_of=<function _writes.<locals>.<lambda> at 0xf...ng=<function _writes.<locals>.<lambda> at 0xf3e46
E    +    where <function register_project at 0xf3e46b6e66c0> = <module 'migration_projects' from '<scratch>/voc-datalake/scripts/workspaces/migration_projects.py'>.register_project
E    +      where <module 'migration_projects' from '<scratch>/voc-datalake/scripts/workspaces/migration_projects.py'> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>.project_rules
E    +    and   RegistryWrites(put_together=<function <lambda> at 0xf3e46c106770>, claim_of=<function _writes.<locals>.<lambda> at 0xf...ng=<function _writes.<locals>.<lambda> at 0xf3e46ab60a90>, same=<function _writes.<locals>.<lambda> at 0xf3e46ab60b40>) = _writes(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, **{'put_together': <
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_registration_writes_only_what_is_missing[both-new]
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `migration_projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_projects_registration_writes_only_what_is_missing`: as its name says. This case: `both-new`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.408.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.408.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.408.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.408.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.408.00: 7.559.00 (6c8e54508, the REJECT rewrites) edited this test's file (test_migrate_copy_projects.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
