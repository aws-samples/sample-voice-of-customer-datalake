---
item: 7.493.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
digest: 19a7de4ae7402b91c4e827fe627a87747794fa9e7b583cd39bacaf040d4efc91
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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
__ test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin __
<scratch>/voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:168: in test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
    assert enrich.call_args.args[1] == {
E   AssertionError: assert {'engagement_...000000000a1']} == {'engagement_...X2Y4A5B6C7D8'}
E     
E     Omitting 2 identical items, use -vv to show
E     Right contains 1 more item:
E     {'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
============================== 1 failed in 2.07s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin
============================== 1 passed in 2.08s ===============================
```

```
============================== 1 passed in 4.12s ===============================
```

```
============================== 1 passed in 4.30s ===============================
```

## Reasons

- **Tests the item.** The enrich queues a workspaces requests naming it and takes its admin.
- **Real path.** The real feature-request enrichment job and routes (lambda/shared/feature_requests_enrich.py, feature_requests_store.py, feature_requests_insights_routes.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the enrich queues the workspace's claimed requests without naming the workspace in the job's message), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.493.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged; taken for voc-eval (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.493.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
