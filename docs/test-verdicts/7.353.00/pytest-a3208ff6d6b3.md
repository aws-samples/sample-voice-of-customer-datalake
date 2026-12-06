---
item: 7.353.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_workspaces_prototype_pins_resume_across_invocations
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_workspaces_prototype_pins_resume_across_invocations
```

## Break

The request's workspace dropped where the slice threads it: in `jobs/workspace_export/entities.py`, `forms = self._aggregates.query('pk', pin_forms_pk(workspace=self.scope),` hands `workspace=None` (the deployment's) instead. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/entities.py b/voc-datalake/lambda/jobs/workspace_export/entities.py
index d2257cd4c..4ed9c9a44 100644
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -411,7 +411,7 @@ class Source:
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

The test file run on this break (2 failed, 2 passed); this test's section, red at its own assertion:

```
__________ test_a_workspaces_prototype_pins_resume_across_invocations __________
voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:222: in test_a_workspaces_prototype_pins_resume_across_invocations
    assert results[-1]['status'] == 'completed', results[-1]
E   AssertionError: {'status': 'failed', 'export_id': 'ex_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}
E   assert 'failed' == 'completed'
E     
E     - completed
E     + failed

FAILED voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_workspaces_prototype_pins_resume_across_invocations
========================= 2 failed, 2 passed in 2.98s ==========================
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

============================== 1 passed in 1.14s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]

============================== 1 passed in 1.08s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_export/test/test_handler.py .         [100%]

============================== 1 passed in 1.06s ===============================
```

## Reasons

What it asserts: Three clock checks an invocation, so hand-overs fall inside a form's pins and between forms: their cursor (the form reached, where the forms' walk resumes and the pin after the last) resumes exactly, no pin twice and none lost, and the count is the rows'. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `jobs/workspace_export/entities.py`, `forms = self._aggregates.query('pk', pin_forms_pk(workspace=self.scope),` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
