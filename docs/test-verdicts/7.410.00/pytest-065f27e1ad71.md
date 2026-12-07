---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_page_reads_the_meta_of_its_own_links_projects_only
digest: 9658127a46498196946c6b87772c5a489c6b5a05a343b4738b48f94f4f5246ad
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the review links (the voc-projects wave, P3): each deployment review link and its registry row into default, the registry row put first.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_page_reads_the_meta_of_its_own_links_projects_only
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `named = link_rules.linked_projects((row for rows in by_family.values() for row in rows), links)` became `named = projects  # voc-eval3 break: every registered project's META read`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..12e0543b9 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1391,7 +1391,7 @@ class LinkRegistries:
                                                                               project_rules.PROJECT_REGISTRY_PK))
         links = link_rules.registry(store.query_partition(PROJECTS_TABLE, link_rules.LINK_REGISTRY_PK))
         # Only the projects this page's links name: a row is judged by its own link's project alone (check_row).
-        named = link_rules.linked_projects((row for rows in by_family.values() for row in rows), links)
+        named = projects  # voc-eval3 break: every registered project's META read
         deleted = frozenset(project for project in named
                             if project in projects and _deleted_in_the_deployment(store, project))
         state = link_rules.LinkState(links, projects, deleted)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__________ test_a_page_reads_the_meta_of_its_own_links_projects_only ___________
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:274: in test_a_page_reads_the_meta_of_its_own_links_projects_only
    assert (metas, guard.state is not None) == (['PROJECT#proj_1'], True)
E   AssertionError: assert (['PROJECT#pr...roj_2'], True) == (['PROJECT#proj_1'], True)
E     
E     At index 0 diff: ['PROJECT#proj_1', 'PROJECT#proj_2'] != ['PROJECT#proj_1']
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_page_reads_the_meta_of_its_own_links_projects_only
========================= 1 failed, 38 passed in 7.36s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.22s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.90s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.21s ===============================
```

## Reasons

The guard reads a project's META only for the projects its page's links name (a row is judged by its own link's project alone): with the registry holding a link of a deleted project too, a page of proj_1's link reads proj_1's META only, and passes. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
