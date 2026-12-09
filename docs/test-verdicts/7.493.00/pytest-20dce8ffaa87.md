---
item: 7.493.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
digest: f6c44661ce65e45e3aab2c954fbad2140a1bcda05380c75fad6078ca15ec13fa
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

the enrich queues the workspace's claimed requests without naming the workspace in the job's message

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_insights_routes.py b/voc-datalake/lambda/shared/feature_requests_insights_routes.py
--- a/voc-datalake/lambda/shared/feature_requests_insights_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_insights_routes.py
@@ -181,7 +181,7 @@
     waiting = [str(request['request_id']) for request in list_requests(scope.table, workspace=scope.workspace)
                if isinstance(request.get('request_id'), str) and wants_backfill(request)]
     claimed = claim_for_backfill(scope.table, waiting[:MAX_BACKFILL], scope.workspace)
-    queued_ids = queue(claimed, scope.workspace)
+    queued_ids = queue(claimed)  # voc-eval break
     # A job that could not be queued must not hold its requests' lease: the next call retries them.
     taken = set(queued_ids)
     release_claims(scope.table, [request_id for request_id in claimed if request_id not in taken], scope.workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py F   [100%]
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:139: in test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
E   AssertionError: assert {'engagement_...000000000a1']} == {'engagement_...X2Y4A5B6C7D8'}
E     
E     Omitting 2 identical items, use -vv to show
E     Right contains 1 more item:
E     {'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `feature_requests_insights_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The enrich queues a workspaces requests naming it and takes its admin.
- **Real path.** The real feature-request enrichment job and routes (lambda/shared/feature_requests_enrich.py, feature_requests_store.py, feature_requests_insights_routes.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the enrich queues the workspace's claimed requests without naming the workspace in the job's message), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.493.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
