---
item: 7.353.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM]
digest: d582613ffd0e7605bcc0f6f603c6fd2312136ae09718cbf33f94c82a11a7664b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 227b080bbdb46ed9154653cc253ee8b0c3c85336
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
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
@@ -366,7 +366,7 @@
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
_ test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM] _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:286: in test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export
    assert handler.handle_event({**queue(world), 'run': run}, Budget())['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM]
============================== 1 failed in 0.95s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export[FEEDBACK_FORM]
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

## Reasons

What it asserts: A carried prototype_pins cursor whose form is not a pin form id (a partition name, another form kind, a number) fails the export as a malformed run before anything is read, so no carried value names a key. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a carried prototype_pins cursor is taken unchecked: `if form is not None and not is_pin_form_id(form):` made `if False:` in `jobs/workspace_export/entities.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.353.00, for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.353.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 44 (at 3fe4e1720) as 7.353.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.353.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree fac0c80e at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 04:45 split of 7.614.00's first commit (227b080bb).
