---
item: 7.475.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_default_lists_its_own_sources_only
digest: 885ed25d7075715fddb4b701da214e89989cc646aca0adf70f1ba6a1d8825e7f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: fc2b52645d923349e0a3b9be8e022dd1a95a614f
tree: 16b65fbaad249265846f20a8538b88377f28854b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_default_lists_its_own_sources_only
```

## Break

In `voc-datalake/lambda/shared/erasure_scope.py`, `return context.slug == DEFAULT_WORKSPACE_SLUG and aggregates is not None and is_migrations_default(; aggregates, context.ws)` became `return False  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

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
+    return False  # voc-eval3 break
 
 
 def refuse_field_in_workspace(field: object, context: WorkspaceContext | None, aggregates: Any = None) -> None:
```

## Red

```
___________________ test_default_lists_its_own_sources_only ____________________
<scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:106: in test_default_lists_its_own_sources_only
    assert (status, body['sources']) == (200, sorted([SOURCE, 'web_returns_portal']))
E   AssertionError: assert (200, []) == (200, ['web_r...example_air'])
E     
E     At index 1 diff: [] != ['web_returns_portal', 'web_trustpilot_example_air']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_default_lists_its_own_sources_only
============================== 1 failed in 2.00s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_default_lists_its_own_sources_only
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.03s ===============================
```

## Reasons

Its counted source and its own profile; another workspace lists none. Real path: the settings API's erasure routes (api/settings_handler.py and shared/erasure_scope.py, the request's own workspace resolver) through the handler over moto's tables, the worker's async invoke a stand-in the test reads; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 16b65fba at fc2b52645d923349e0a3b9be8e022dd1a95a614f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
