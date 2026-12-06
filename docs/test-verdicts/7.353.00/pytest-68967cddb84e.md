---
item: 7.353.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM]
digest: f0b9b7aa0cee9ca566c5fe38d4254430d92ebd4dfe493950cbbd206ceba7d7c8
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's export holds its prototypes' pins, and an erasure that changes a workspace's pin closes its exports (part 3b of slice 3h-S7 of docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM]'
```

## Break

A carried prototype_pins cursor is taken unchecked: `if form is not None and not is_pin_form_id(form):` made `if False:` in `jobs/workspace_export/entities.py`. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/entities.py b/voc-datalake/lambda/jobs/workspace_export/entities.py
index d2257cd4c..efd87a088 100644
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -287,7 +287,7 @@ def check_pins_cursor(cursor: Mapping[str, Any]) -> None:
     """A carried prototype_pins cursor names a pin form id or none (between forms); anything else is a run state no
     release wrote, refused before its form id reaches a key (``Source._pins_page``)."""
     form = cursor.get('form')
-    if form is not None and not is_pin_form_id(form):
+    if False:
         raise ValueError('the pins cursor names no pin form')
 
 
```

## Red

The test file run on this break (3 failed, 76 passed); this test's section, red at its own assertion:

```
_ test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM] _
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:240: in test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export
    assert handler.handle_event({**queue(world), 'run': run}, Budget())['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed

FAILED voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM]
======================== 3 failed, 76 passed in 13.74s =========================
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

voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]

============================== 1 passed in 0.31s ===============================
```

## Reasons

What it asserts: A carried prototype_pins cursor whose form is not a pin form id (a partition name, another form kind, a number) fails the export as a malformed run before anything is read, so no carried value names a key. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a carried prototype_pins cursor is taken unchecked: `if form is not None and not is_pin_form_id(form):` made `if False:` in `jobs/workspace_export/entities.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
