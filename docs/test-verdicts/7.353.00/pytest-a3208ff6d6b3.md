---
item: 7.353.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_workspaces_prototype_pins_resume_across_invocations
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_workspaces_prototype_pins_resume_across_invocations
```

## Break

The request's workspace dropped where the slice threads it: in `jobs/workspace_export/entities.py`, `forms = self._aggregates.query('pk', pin_forms_pk(workspace=self.scope),` hands `workspace=None` (the deployment's) instead. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/entities.py b/voc-datalake/lambda/jobs/workspace_export/entities.py
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -602,7 +602,7 @@
         form, forms_start = cursor.get('form'), cursor.get('forms_start')
         pin_start = cursor.get('start')
         if not isinstance(form, str):  # None between forms; any other value is refused by check_pins_cursor
-            forms = self._aggregates.query('pk', pin_forms_pk(workspace=self.scope),
+            forms = self._aggregates.query('pk', pin_forms_pk(workspace=None),
                                            **sort_key('begins_with(#sk, :pin)', {':pin': PIN_FORM_SK_PREFIX}),
                                            Limit=1, **start(forms_start))
             found = items(forms)
```

## Red

```
__________ test_a_workspaces_prototype_pins_resume_across_invocations __________
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:269: in test_a_workspaces_prototype_pins_resume_across_invocations
    cursors = _handed_pins_cursors(world)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:259: in _handed_pins_cursors
    assert results[-1]['status'] == 'completed', results[-1]
E   AssertionError: {'status': 'failed', 'export_id': 'ex_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}
E   assert 'failed' == 'completed'
E     
E     - completed
E     + failed
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_workspaces_prototype_pins_resume_across_invocations
============================== 1 failed in 1.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_workspaces_prototype_pins_resume_across_invocations
============================== 1 passed in 1.78s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

```
============================== 1 passed in 1.98s ===============================
```

## Reasons

What it asserts: Three clock checks an invocation, so hand-overs fall inside a form's pins and between forms: their cursor (the form reached, where the forms' walk resumes and the pin after the last) resumes exactly, no pin twice and none lost, and the count is the rows'. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `jobs/workspace_export/entities.py`, `forms = self._aggregates.query('pk', pin_forms_pk(workspace=self.scope),` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.353.00, for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.353.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 44 (at 3fe4e1720) as 7.353.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.353.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree fac0c80e at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 04:45 split of 7.614.00's first commit (227b080bb).
