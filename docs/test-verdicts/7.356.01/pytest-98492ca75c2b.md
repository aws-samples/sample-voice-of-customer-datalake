---
item: 7.356.01
test: voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py::TestAPrototypePinIsStoredNotQueued::test_a_pin_is_saved_counted_and_logged_by_id
digest: fa71d6a7232c19492b07a29bc37b8811130d7b467e6c6a3a99213d2eaae0baee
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

Two mutation tests brought to 7.314.00 and 7.315.00 (tests only; no behaviour change).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py::TestAPrototypePinIsStoredNotQueued::test_a_pin_is_saved_counted_and_logged_by_id
```

## Break

The stored pin is logged without its form's id: `extra={'form_id': form.get('form_id'), …}` made `'form_id': None` in `api/feedback_form_handler.py`'s pin path. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/feedback_form_handler.py b/voc-datalake/lambda/api/feedback_form_handler.py
index cb73602b5..cae2b94c2 100644
--- a/voc-datalake/lambda/api/feedback_form_handler.py
+++ b/voc-datalake/lambda/api/feedback_form_handler.py
@@ -1611,7 +1611,7 @@ def _submit_prototype_pin(form: dict, body: dict, scope: WorkspaceScope | None)
         logger.exception(f"Error storing pin for form {form.get('form_id')}: {type(e).__name__}")
         raise ServiceError('Failed to save the pin. Please try again.') from e
     metrics.add_metric(name='PrototypePinSubmitted', unit='Count', value=1)
-    logger.info('Stored prototype pin', extra={'form_id': form.get('form_id'), 'pin_id': item['pin_id'],
+    logger.info('Stored prototype pin', extra={'form_id': None, 'pin_id': item['pin_id'],
                                                  'flagged': item['flagged']})
     message = form.get('success_message') if isinstance(form.get('success_message'), str) else ''
     return {'success': True, 'pin_id': item['pin_id'],
```

## Red

The test file run on this break (1 failed); this test's section, red at its own assertion:

```
_ TestAPrototypePinIsStoredNotQueued.test_a_pin_is_saved_counted_and_logged_by_id _
voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py:893: in test_a_pin_is_saved_counted_and_logged_by_id
    logger.info.assert_called_once_with('Stored prototype pin',
E   AssertionError: expected call not found.
E   Expected: info('Stored prototype pin', extra={'form_id': 'pf_00000000000000a1', 'pin_id': 'pin_20261206120000394337de9480', 'flagged': False})
E     Actual: info('Stored prototype pin', extra={'form_id': None, 'pin_id': 'pin_20261206120000394337de9480', 'flagged': False})
E   
E   pytest introspection follows:
E   
E   Kwargs:
E   assert {'extra': {'f...gged': False}} == {'extra': {'f...gged': False}}
E     
E     Differing items:
E     {'extra': {'form_id': None, 'pin_id': 'pin_20261206120000394337de9480', 'flagged': False}} != {'extra': {'form_id': 'pf_00000000000000a1', 'pin_id': 'pin_20261206120000394337de9480', 'flagged': False}}
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py::TestAPrototypePinIsStoredNotQueued::test_a_pin_is_saved_counted_and_logged_by_id
============================== 1 failed in 0.49s ===============================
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

voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py .    [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py .    [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feedback_form_handler_mutation.py .    [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

What it asserts: test a pin is saved counted and logged by id. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the stored pin is logged without its form's id: `extra={'form_id': form.get('form_id'), …}` made `'form_id': None` in `api/feedback_form_handler.py`'s pin path. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
