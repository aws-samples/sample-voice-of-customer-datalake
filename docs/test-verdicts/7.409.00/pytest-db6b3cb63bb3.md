---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_page_backed_prototype_dropping_its_url_keeps_its_html_format
digest: c5df5f1f4b1be568b6f18ebea32ea51868d862a3d85e749bec824bad11b4cc01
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

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_page_backed_prototype_dropping_its_url_keeps_its_html_format
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `changed[PROTOTYPE_FORMAT] = HTML_FORMAT` became `pass  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
index fc5fc1b62..926499681 100644
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -259,7 +259,7 @@ def rewritten(item: dict[str, Any]) -> dict[str, Any]:
         # The generator reads a revision's base from its page on the format or the URL (document_generator/handler.py
         # ``_prior_prototype_html``), else from ``content``: the URL dropped, the format keeps that decision (the
         # page is HTML, always ``….html``; a JSON spec was only ever inline).
-        changed[PROTOTYPE_FORMAT] = HTML_FORMAT
+        pass  # voc-eval3 break
     return changed
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_page_backed_prototype_dropping_its_url_keeps_its_html_format ______
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:304: in test_a_page_backed_prototype_dropping_its_url_keeps_its_html_format
    assert (page.get('prototype_format'), 'prototype_url' in page) == ('html', False)
E   AssertionError: assert (None, False) == ('html', False)
E     
E     At index 0 diff: None != 'html'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_page_backed_prototype_dropping_its_url_keeps_its_html_format
======================== 1 failed, 630 passed in 25.45s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 2.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.17s ===============================
```

## Reasons

The generator reads a revision's base from its page when the row says ``prototype_format: 'html'`` or holds a ``prototype_url`` (jobs/document_generator/handler.py ``_prior_prototype_html``), else from ``content``: a row whose only sign was the URL the copy drops gets the format instead, so a revision in default still builds from its page, never from an empty ``content`` (the page is HTML, whatever format the row says). An inline row, and a page-backed one without a URL, are copied as they are: the generator's decision there does not change. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
