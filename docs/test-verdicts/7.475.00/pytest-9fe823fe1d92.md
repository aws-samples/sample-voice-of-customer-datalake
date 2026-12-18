---
item: 7.475.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_default_lists_its_own_sources_only
digest: a158eef63ed2280f7c99eee5bfa21f50a1e92dc2b247c5407100b271f849051d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
--- a/voc-datalake/lambda/shared/erasure_scope.py
+++ b/voc-datalake/lambda/shared/erasure_scope.py
@@ -127,1 +127,1 @@
-    return aggregates is not None and is_migrations_default(aggregates, context.ws)
+    return False  # voc-eval2 refit
```

## Red

```
___________________ test_default_lists_its_own_sources_only ____________________
<scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:107: in test_default_lists_its_own_sources_only
    assert (status, body['sources']) == (200, sorted([SOURCE, 'web_returns_portal']))
E   AssertionError: assert (200, []) == (200, ['web_r...example_air'])
E     
E     At index 1 diff: [] != ['web_returns_portal', 'web_trustpilot_example_air']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_default_lists_its_own_sources_only
============================== 1 failed in 2.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_default_lists_its_own_sources_only
============================== 1 passed in 2.00s ===============================
```

```
============================== 1 passed in 1.99s ===============================
```

```
============================== 1 passed in 2.03s ===============================
```

## Reasons

Its counted source and its own profile; another workspace lists none. Real path: the settings API's erasure routes (api/settings_handler.py and shared/erasure_scope.py, the request's own workspace resolver) through the handler over moto's tables, the worker's async invoke a stand-in the test reads; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Refitted** by voc-eval2/1 at 2038bc33e: the Break above is the earlier one's rule on the code as 7.615.00 left it (default never its own whole source: `whole_source_in`'s default branch); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
