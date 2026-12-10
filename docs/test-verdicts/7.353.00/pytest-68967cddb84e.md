---
item: 7.353.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM]
digest: 1cfc046fa8d26b9a2ad472c315b79cc501238ee987c41dc92b9af3b99d1a9eff
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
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
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -321,7 +321,7 @@
     anything else is a run state no release wrote, refused (ValueError) before any of it reaches a key
     (``Source._pins_page``)."""
     form = cursor.get('form')
-    if form is not None and not is_pin_form_id(form):
+    if False:
         raise ValueError('the pins cursor names no pin form')
     if cursor.get('stage') not in (None, PINS_FROM_PROTOTYPES):
         raise ValueError('the pins cursor names no stage')
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py F         [100%]
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:249: in test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM]
========================= 1 failed, 1 warning in 0.70s =========================
```

## Green

After `entities.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: A carried prototype_pins cursor whose form is not a pin form id (a partition name, another form kind, a number) fails the export as a malformed run before anything is read, so no carried value names a key. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a carried prototype_pins cursor is taken unchecked: `if form is not None and not is_pin_form_id(form):` made `if False:` in `jobs/workspace_export/entities.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.353.00, for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.353.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
