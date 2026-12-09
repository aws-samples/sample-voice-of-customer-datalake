---
item: 7.439.00
test: voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
digest: e20e6bbe6b1ddc39df55527b4fd0eefd4fbf75268dd3437686353a14f0ecef07
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 418943abe41baf53e2009c5e060f9aa5ea1e2d12
tree: 1dfa638498d0800f6fb9442287ce94c6e669bf9c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context: the settings API takes a company-logo key by the prototype reader's rule, so the two agree on every key a design-system row may hold (the item 3h-S7 left: voc-mp-g's "the settings AP…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 26's frozen tip (the `tree` above) with its two staged landing-fix files copied in, on Python 3.15.2. The author's tree was not edited. Recorded at 296ec03c9.

## Break

GET promotes whatever key the row names as pending, a reference's included.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1717,7 +1717,7 @@
         return None
     item = company_context.get_design_system_row(table, workspace=workspace)
     current = company_logo.uploaded_logo_key(item.get(LOGO_KEY_ATTR), workspace)
-    pending = company_logo.uploaded_logo_key(item.get(LOGO_PENDING_KEY_ATTR), workspace)
+    pending = item.get(LOGO_PENDING_KEY_ATTR)  # voc-eval break
     if pending and _uploaded(pending):
         try:
             table_view(workspace, table).update_item(
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png] _
voc-datalake/lambda/api/test/test_settings_logo_key_shape.py:93: in test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos
    assert 'logo_url' not in body
E   AssertionError: assert 'logo_url' not in {'tokens': {'colors': [], 'typography': []}, 'guidelines': 'Calm.', 'components': [], 'references': [], ...}
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-09 12:00:00,602+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261011643424720'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='261011643426064'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='261011643426400'>","cpu_ms":10.2,"wall_ms":10.2,"cpu_pct_of_allocation":690.9,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796817600603,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='261011643424720'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
============================== 1 failed in 0.69s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_settings_logo_key_shape.py .           [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_settings_logo_key_shape.py .           [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_settings_logo_key_shape.py .           [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

- **Tests the item.** Get promotes no pending key that is not an uploaded logos.
- **Real path.** The real settings API handler (api/settings_handler.py) and shared/company_logo.py, driven through the route against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (gET promotes whatever key the row names as pending, a reference's included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 26 as 7.439.00 (at 296ec03c9, tree 61b26226), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.439.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 5f4804ab at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval2 (voc-lead's 09:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
