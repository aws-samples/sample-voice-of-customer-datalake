---
item: 7.493.00
test: voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_a_job_naming_a_workspace_enriches_its_request_against_its_categories
digest: f03f697fcb0c245c774f049c083336ad39744e3091a7b069623f16b4d8131290
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 418943abe
tree: f3ee30ba10b1e049c94ba42b1178cd2fe9b64d9b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B2b-2 (voc-mp-g's design, voc-lead.md 21:15; on B2b-1, 7.492.00): a workspace's requests are enriched in that workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_a_job_naming_a_workspace_enriches_its_request_against_its_categories
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

the job enriches against the deployment's categories whatever workspace it names: the answer's onboarding is not one, so the stored category is None

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_enrich.py b/voc-datalake/lambda/shared/feature_requests_enrich.py
--- a/voc-datalake/lambda/shared/feature_requests_enrich.py
+++ b/voc-datalake/lambda/shared/feature_requests_enrich.py
@@ -383,7 +383,7 @@
         logger.warning('Enrichment job without a valid request id')
         return {'status': 'ignored'}
     table = engagement_config.feature_requests_table()
-    categories = _categories(workspace)
+    categories = _categories(None)  # voc-eval break
     outcomes: dict[str, int] = {}
     for index, request_id in enumerate(ids):
         if index and _out_of_time(context):
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py F [100%]
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py:65: in test_a_job_naming_a_workspace_enriches_its_request_against_its_categories
E   AssertionError: assert ('ok', None) == ('ok', 'onboarding')
E     
E     At index 1 diff: None != 'onboarding'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_a_job_naming_a_workspace_enriches_its_request_against_its_categories
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `feature_requests_enrich.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A job naming a workspace enriches its request against its categories.
- **Real path.** The real feature-request enrichment job and routes (lambda/shared/feature_requests_enrich.py, feature_requests_store.py, feature_requests_insights_routes.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the job enriches against the deployment's categories whatever workspace it names: the answer's onboarding is not one, so the stored category is None), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.493.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
