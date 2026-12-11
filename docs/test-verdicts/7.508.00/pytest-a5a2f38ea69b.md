---
item: 7.508.00
test: voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_no_enrichment_is_kept_once_its_request_is_being_deleted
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_no_enrichment_is_kept_once_its_request_is_being_deleted
```

## Break

In `voc-datalake/lambda/shared/feature_requests_enrich.py`, `if put_beside_request(table, item) == REQUEST_GONE:` became `table.put_item(Item=dict(item))  # voc-eval3 break; if False:`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_enrich.py b/voc-datalake/lambda/shared/feature_requests_enrich.py
--- a/voc-datalake/lambda/shared/feature_requests_enrich.py
+++ b/voc-datalake/lambda/shared/feature_requests_enrich.py
@@ -326,7 +326,8 @@
         item = {**enrichment_version_key(request_id, enrichment, workspace), 'request_id': request_id,
                 ENRICHMENT_FIELD: dict(enrichment)}
         # Beside its request only while the request stands, not being deleted (7.508.00): never left unlisted.
-        if put_beside_request(table, item) == REQUEST_GONE:
+        table.put_item(Item=dict(item))  # voc-eval3 break
+        if False:
             logger.info('Feature request enrichment version not kept: the request is gone or being deleted',
                         extra={'request_id': request_id})
     except (ClientError, BotoCoreError, ValueError):  # a conflict kept up, a connection error, no key parts
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_no_enrichment_is_kept_once_its_request_is_being_deleted _________
voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py:159: in test_no_enrichment_is_kept_once_its_request_is_being_deleted
    assert [row['sk'] for row in _rows(table, WS)] == ['META']
E   AssertionError: assert ['ENRICH#2026...aaaa', 'META'] == ['META']
E     
E     At index 0 diff: 'ENRICH#2026-12-09T00:00:00Z#aaaaaaaaaaaaaaaa' != 'META'
E     Left contains one more item: 'META'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_no_enrichment_is_kept_once_its_request_is_being_deleted
============================== 1 failed in 0.60s ===============================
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

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.59s ===============================
```

## Reasons

`test_no_enrichment_is_kept_once_its_request_is_being_deleted`: as its name says. Real path: the feature requests' store (shared/feature_requests_store.py, feature_requests_enrich.py, jobs/retention/boards_rekey.py) over moto's table, for the deployment and a workspace; a write's conflict injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
