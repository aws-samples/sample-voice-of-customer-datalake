---
item: 7.475.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_cut_over_is_left_to_the_worker
digest: f82cb9885ab2a10a3dc0689b08d5bbcdf47c9cb617c79b307d0e522ed0050083
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 1745a8fdf
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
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
@@ -2995,6 +2995,8 @@
     if not RETENTION_FUNCTION:
         raise ConfigurationError('Retention worker not configured')
     body = json_object_body(app)
+    if __import__('shared.migration_freeze', fromlist=['_']).deployment_frozen(get_workspaces_table()):  # voc-eval break
+        raise ConflictError('frozen')
     refuse_field_in_workspace(body.get('field'), context, _configured_table())
     if context is None:
         _refuse_a_deployment_erasure_past_the_move(body.get('field'))
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py F [100%]
voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:161: in test_the_cut_over_is_left_to_the_worker
E   AssertionError: {'success': False, 'error': 'frozen'}
E   assert 409 == 202
FAILED voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_cut_over_is_left_to_the_worker
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py . [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py . [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py . [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

## Reasons

M3's freeze row stands: the route reads no migration row and starts the job; the worker fails it, named, before anything is read (jobs/retention/test/test_default_whole_source_erasure.py, inside the cut-over). Real path: the settings API's erasure routes (api/settings_handler.py and shared/erasure_scope.py, the request's own workspace resolver) through the handler over moto's tables, the worker's async invoke a stand-in the test reads; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's carry of 7.613.00 at 1745a8fdf (tree 091c182f), for its own evaluator, voc-eval3 (voc-lead's 07:20: voc-eval takes its entries; voc-eval2's 18:32 handed it back): the carry moved this test's digest, and the earlier verdict's Break no longer places (7.613.00's source list moved start_erasure_route's lines; a deployment's refusal past the move now follows the workspace's). The Break above is the same rule re-placed on today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
