---
item: 7.439.00
test: voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
digest: 5cebb624a3ce5555b0c2188586bf26f9c97103772d402047b1e0db7843b5c65d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) GET promotes whatever key the row names as pending, a reference's included.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index ddd723d64..d6653744d 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1722,7 +1722,7 @@ def _current_logo_key(table, workspace: WorkspaceScope | None) -> str | None:
         return None
     item = company_context.get_design_system_row(table, workspace=workspace)
     current = company_logo.uploaded_logo_key(item.get(LOGO_KEY_ATTR), workspace)
-    pending = company_logo.uploaded_logo_key(item.get(LOGO_PENDING_KEY_ATTR), workspace)
+    pending = item.get(LOGO_PENDING_KEY_ATTR)  # voc-eval break
     if pending and _uploaded(pending):
         if not deployment_freeze.read_may_write(None if workspace is None else workspace.ws):
             return pending
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png] _
voc-datalake/lambda/api/test/test_settings_logo_key_shape.py:93: in test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos
    assert 'logo_url' not in body
E   AssertionError: assert 'logo_url' not in {'tokens': {'colors': [], 'typography': []}, 'guidelines': 'Calm.', 'components': [], 'references': [], ...}
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"log_invocation_cost:70","message":"invocation_cost","timestamp":"2026-12-11 12:00:00,766+0000","service":"test-voc-api","cold_start":true,"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274572175378144'>","function_memory_size":256,"function_arn":"<MagicMock name='mock.lambda_context.invoked_function_arn' id='274572175379488'>","function_request_id":"<MagicMock name='mock.lambda_context.aws_request_id' id='274572175379824'>","cpu_ms":12.8,"wall_ms":12.8,"cpu_pct_of_allocation":691.0,"workspace_id":"UNATTRIBUTED"}
{"_aws":{"Timestamp":1796990400767,"CloudWatchMetrics":[{"Namespace":"VoC","Dimensions":[["function_name","service"]],"Metrics":[{"Name":"ColdStart","Unit":"Count"}]}]},"function_name":"<MagicMock name='mock.lambda_context.function_name' id='274572175378144'>","service":"test-voc-api","ColdStart":[1.0]}
------------------------------ Captured log call -------------------------------
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
============================== 1 failed in 0.87s ===============================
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

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_settings_logo_key_shape.py .           [100%]

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_settings_logo_key_shape.py .           [100%]

============================== 1 passed in 0.78s ===============================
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
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
