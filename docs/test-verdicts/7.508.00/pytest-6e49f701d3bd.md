---
item: 7.508.00
test: voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_request_being_deleted_shows_no_mark_in_its_view
digest: 95e16b467eadac6b353241d8288975e3f87c39fad6e9c9d28576bb560aff7b70
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

3h, the feedback boards' workspace form, B4c (on 7.506.00; its review's first-principles finding): a +1 never outlives its request.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_request_being_deleted_shows_no_mark_in_its_view
```

## Break

In `voc-datalake/lambda/shared/feature_requests_store.py`, `_HIDDEN: Final = frozenset({'version', 'enrich_queued_at', DELETING})` became `_HIDDEN: Final = frozenset({'version', 'enrich_queued_at'})  # voc-eval3 break`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -112,7 +112,7 @@
     kept enrichment's check, ``put_beside_request``): ``_retry_conflict``. Every writer of a META goes through it."""
     return _retry_conflict(write, _met_a_transaction)
 # Bookkeeping, not request content: the row version and the enrichment backfill's lease.
-_HIDDEN: Final = frozenset({'version', 'enrich_queued_at', DELETING})
+_HIDDEN: Final = frozenset({'version', 'enrich_queued_at'})  # voc-eval3 break
 # Set on a +1 an erasure re-keyed without its email (jobs/retention/boards_rekey.py): it still counts once.
 DEIDENTIFIED_FIELD: Final = 'deidentified_at'
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_a_request_being_deleted_shows_no_mark_in_its_view ____________
voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py:166: in test_a_request_being_deleted_shows_no_mark_in_its_view
    assert requests.DELETING not in requests.request_view(item, 'sales')
E   AssertionError: assert 'delete_started_at' not in {'request_id': 'fr_00000000000000f1', 'board_id': 'brd_sales', 'title': 'Split invoices', 'delete_started_at': 'now', ...}
E    +  where 'delete_started_at' = requests.DELETING
E    +  and   {'request_id': 'fr_00000000000000f1', 'board_id': 'brd_sales', 'title': 'Split invoices', 'delete_started_at': 'now', ...} = <function request_view at 0xfd4a677fcf60>({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FR#fr_00000000000000f1', 'sk': 'META', 'request_id': 'fr_00000000000000f1', 'board_id': 'brd_sales', ...}, 'sales')
E    +    where <function request_view at 0xfd4a677fcf60> = requests.request_view
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_request_being_deleted_shows_no_mark_in_its_view
============================== 1 failed in 0.61s ===============================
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

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.52s ===============================
```

## Reasons

`test_a_request_being_deleted_shows_no_mark_in_its_view`: as its name says. Real path: the feature requests' store (shared/feature_requests_store.py, feature_requests_enrich.py, jobs/retention/boards_rekey.py) over moto's table, for the deployment and a workspace; a write's conflict injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
