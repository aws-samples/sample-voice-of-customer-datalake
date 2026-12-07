---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_and_its_registry_row_on_different_pages_copy_alike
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_and_its_registry_row_on_different_pages_copy_alike
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `self.state = link_rules.LinkState({}, frozenset(), frozenset()); return` became `return  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..f2f1e6210 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1384,8 +1384,7 @@ class LinkRegistries:
     def __call__(self, by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
         self.state = None  # never a page's state left from another: set only once this page passed
         if not any(by_family.values()):
-            self.state = link_rules.LinkState({}, frozenset(), frozenset())
-            return
+            return  # voc-eval3 break
         store = self._store
         projects = frozenset(str(row['sk']) for row in store.query_partition(PROJECTS_TABLE,
                                                                               project_rules.PROJECT_REGISTRY_PK))
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_a_link_and_its_registry_row_on_different_pages_copy_alike ________
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:211: in test_a_link_and_its_registry_row_on_different_pages_copy_alike
    assert report['families']['docshares'] == {'read': 2, 'copied': 1, 'already': 1, 'changed': 0, 'listed': 1,
E   AssertionError: assert {'read': 1, '...nged': 0, ...} == {'read': 2, '...nged': 0, ...}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'already': 0} != {'already': 1}
E     {'listed_already': 0} != {'listed_already': 1}
E     {'read': 1} != {'read': 2}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_and_its_registry_row_on_different_pages_copy_alike
========================= 2 failed, 37 passed in 7.09s =========================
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

============================== 1 passed in 1.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.04s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 2.18s ===============================
```

## Reasons

One row a page: the link's registry row is put with whichever of the two the Scan meets first. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
