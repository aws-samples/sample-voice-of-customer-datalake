---
item: 7.475.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_cut_over_is_left_to_the_worker
digest: 054937e940391c355667c79c876ced3036b9ab4f444e72b3f2554c0ce1045700
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 5a86bab0ddc4cfd09c32b5a281c021b9e210b09d
tree: ad970e4a9c0aa941b0adb3156d5503f27019bde1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Default's own whole-source erasure: a route past the move for erasing one of default's sources.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_cut_over_is_left_to_the_worker
```

## Break

In `voc-datalake/lambda/api/settings_handler.py`, `(nothing)` became `if __import__('shared.migration_freeze', fromlist=['_']).deployment_frozen(get_workspaces_table()):  # voc-eval3 break; raise ConflictError('frozen')`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2908,6 +2908,8 @@
     if not RETENTION_FUNCTION:
         raise ConfigurationError('Retention worker not configured')
     body = json_object_body(app)
+    if __import__('shared.migration_freeze', fromlist=['_']).deployment_frozen(get_workspaces_table()):  # voc-eval3 break
+        raise ConflictError('frozen')
     refuse_field_in_workspace(body.get('field'), context, _configured_table())
     request = _erasure_request(body, context)
     job = _new_erasure_job(request, event, context)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___________________ test_the_cut_over_is_left_to_the_worker ____________________
voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:148: in test_the_cut_over_is_left_to_the_worker
    assert status == 202, body
E   AssertionError: {'success': False, 'error': 'frozen'}
E   assert 409 == 202

FAILED voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_cut_over_is_left_to_the_worker
========================= 1 failed, 8 passed in 1.37s ==========================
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

voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py . [100%]

============================== 1 passed in 0.92s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py . [100%]

============================== 1 passed in 0.92s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py . [100%]

============================== 1 passed in 0.87s ===============================
```

## Reasons

M3's freeze row stands: the route reads no migration row and starts the job; the worker fails it, named, before anything is read (jobs/retention/test/test_default_whole_source_erasure.py, inside the cut-over). Real path: the settings API's erasure routes (api/settings_handler.py and shared/erasure_scope.py, the request's own workspace resolver) through the handler over moto's tables, the worker's async invoke a stand-in the test reads; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
