---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_the_backfills_progress_row_is_not_a_link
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_the_backfills_progress_row_is_not_a_link
```

## Break

In `voc-datalake/scripts/workspaces/migration_links.py`, `copies = [copy_of(links[share_id]) for share_id in sorted({link_of(item) for item in items})]` became `copies = [copy_of(item) for item in items]  # voc-eval3 break: the page's rows, not their registry rows`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_links.py b/voc-datalake/scripts/workspaces/migration_links.py
index da092e919..86b44b504 100644
--- a/voc-datalake/scripts/workspaces/migration_links.py
+++ b/voc-datalake/scripts/workspaces/migration_links.py
@@ -126,5 +126,5 @@ def register_links(items: Iterable[Mapping[str, Any]], links: Mapping[str, Mappi
     """Before a page's rows are copied, each link's registry row in default (``copy_of`` makes it as the Scan does),
     put only if absent, once per page (migration_copy.py ``register_rows``). Refused (``registry_differs``) when its
     key holds another row."""
-    copies = [copy_of(links[share_id]) for share_id in sorted({link_of(item) for item in items})]
+    copies = [copy_of(item) for item in items]  # voc-eval3 break: the page's rows, not their registry rows
     return copier.register_rows(copies, put_new=put_new, existing=existing, refused=lambda: Refused(REGISTRY_DIFFERS))
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________________ test_the_backfills_progress_row_is_not_a_link _________________
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:187: in test_the_backfills_progress_row_is_not_a_link
    assert (report['outcome'], report['families']['docshares']['copied']) == ('copied', 1)
E   AssertionError: assert ('copied', 0) == ('copied', 1)
E     
E     At index 1 diff: 0 != 1
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_the_backfills_progress_row_is_not_a_link
=================== 6 failed, 697 passed in 72.51s (0:01:12) ===================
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

============================== 1 passed in 0.94s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 0.95s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.05s ===============================
```

## Reasons

A stopped backfill's progress row sits in the registry beside its marker: neither is a link, neither refuses. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
