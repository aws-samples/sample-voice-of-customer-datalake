---
item: 7.475.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
digest: f82cb9885ab2a10a3dc0689b08d5bbcdf47c9cb617c79b307d0e522ed0050083
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
```

## Break

In `voc-datalake/lambda/shared/erasure_scope.py`, `return context.slug == DEFAULT_WORKSPACE_SLUG and aggregates is not None and is_migrations_default(; aggregates, context.ws)` became `return aggregates is not None and is_migrations_default(aggregates, context.ws)  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/erasure_scope.py b/voc-datalake/lambda/shared/erasure_scope.py
--- a/voc-datalake/lambda/shared/erasure_scope.py
+++ b/voc-datalake/lambda/shared/erasure_scope.py
@@ -120,8 +120,7 @@
     fails, named, before anything is read or deleted, and the route needs no read of voc-workspaces' migration rows."""
     if context is None:
         return True
-    return context.slug == DEFAULT_WORKSPACE_SLUG and aggregates is not None and is_migrations_default(
-        aggregates, context.ws)
+    return aggregates is not None and is_migrations_default(aggregates, context.ws)  # voc-eval3 break
 
 
 def refuse_field_in_workspace(field: object, context: WorkspaceContext | None, aggregates: Any = None) -> None:
```

## Red

```
____________ test_another_workspace_m2_named_is_refused_by_its_slug ____________
<scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:151: in test_another_workspace_m2_named_is_refused_by_its_slug
    assert (status, body['error']) == (400, erasure_scope.WHOLE_SOURCE_NOT_IN_WORKSPACES)
E   assert (400, 'Unknown source') == (400, 'An era...yment admin.')
E     
E     At index 1 diff: 'Unknown source' != "An erasure in a workspace is by author, source_id, csv_row_id or email: a whole-source erasure is the deployment's, or default's own inside default. Send it without X-Workspace-Id as a deployment admin."
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
============================== 1 failed in 2.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
============================== 1 passed in 2.11s ===============================
```

```
============================== 1 passed in 2.45s ===============================
```

```
============================== 1 passed in 2.03s ===============================
```

## Reasons

The create-default record naming acme, slug ``acme``: refused by the slug alone, nothing started. Real path: the settings API's erasure routes (api/settings_handler.py and shared/erasure_scope.py, the request's own workspace resolver) through the handler over moto's tables, the worker's async invoke a stand-in the test reads; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 17:24 (7.613.00 carried as 1745a8fdf).
