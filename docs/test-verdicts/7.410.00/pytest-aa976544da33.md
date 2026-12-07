---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_deleted_projects_link_on_its_own_page_is_refused[True]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_deleted_projects_link_on_its_own_page_is_refused[True]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return meta is None or is_project_tombstone(dict(meta))` became `return meta is None  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..71a8cdc89 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1405,7 +1405,7 @@ def _deleted_in_the_deployment(store: Store, project: str) -> bool:
     """Whether the deployment deleted ``project``: its ``META`` a tombstone (shared/project_writes.py
     ``is_project_tombstone``), or gone."""
     meta = store.read_source(PROJECTS_TABLE, project_meta_key(project, workspace=None))  # deployment: the source's
-    return meta is None or is_project_tombstone(dict(meta))
+    return meta is None  # voc-eval3 break
 
 
 def _links_read(step: str, guard: PageGuard) -> link_rules.LinkState | None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_a_deleted_projects_link_on_its_own_page_is_refused[True] _________
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:284: in test_a_deleted_projects_link_on_its_own_page_is_refused
    assert (report['status'], report['reason']) == ('refused', 'deleted_project_link')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_deleted_projects_link_on_its_own_page_is_refused[True]
========================= 6 failed, 33 passed in 7.66s =========================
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

============================== 1 passed in 2.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.03s ===============================
```

## Reasons

One row a page: the deleted project's link refuses when its own page is judged (its project's META read for that page), before anything of that page is written. This case: `True`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
