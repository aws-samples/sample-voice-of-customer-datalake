---
item: 7.353.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_workspaces_prototype_pins_resume_across_invocations
digest: a27b6cb0812ba5e76d2a6d0228e88b62c944d612418425675a0f272762a4e387
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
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
@@ -465,7 +465,7 @@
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
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py F         [100%]
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:267: in test_a_workspaces_prototype_pins_resume_across_invocations
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:257: in _handed_pins_cursors
E   AssertionError: {'status': 'failed', 'export_id': 'ex_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}
E   assert 'failed' == 'completed'
E     
E     - completed
E     + failed
FAILED voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_workspaces_prototype_pins_resume_across_invocations
========================= 1 failed, 1 warning in 1.05s =========================
```

## Green

After `entities.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]
========================= 1 passed, 1 warning in 1.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]
========================= 1 passed, 1 warning in 1.22s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]
========================= 1 passed, 1 warning in 1.21s =========================
```

## Reasons

What it asserts: Three clock checks an invocation, so hand-overs fall inside a form's pins and between forms: their cursor (the form reached, where the forms' walk resumes and the pin after the last) resumes exactly, no pin twice and none lost, and the count is the rows'. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `jobs/workspace_export/entities.py`, `forms = self._aggregates.query('pk', pin_forms_pk(workspace=self.scope),` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.353.00, for its own evaluator (voc-eval3), at the Mac's 20:57 split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.353.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 44 (at 3fe4e1720) as 7.353.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.353.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8): train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold. Red in the file's own helper `_handed_pins_cursors` at its own assert, as the earlier accepted verdict was (the test's first step is that helper's run to its end).
