---
item: 7.493.00
test: voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_deleting_a_workspaces_request_deletes_its_kept_enrichments_there
digest: 0dddcfc7b60ed9cc0fff4b0787464243b3c826272918fa2fd370f3b87994497c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 688a5a0a4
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

3h, the feedback boards' workspace form, B2b-2 (voc-mp-g's design, voc-lead.md 21:15; on B2b-1, 7.492.00): a workspace's requests are enriched in that workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_deleting_a_workspaces_request_deletes_its_kept_enrichments_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

A workspace request's delete reads its kept enrichments from the deployment's partition, so the workspace's enrichments stay and the deployment's request of the same id loses its own.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -412,7 +412,8 @@
     # on (``put_beside_request``). Past MAX_DELETE_PASSES the delete stops with the request still listed (its rows
     # reachable, new ones refused), and running it again goes on; then the META.
     for attempt in range(MAX_DELETE_PASSES):
-        rows = _partition_rows(table, request_id, workspace)
+        kept_here = [row for row in _partition_rows(table, request_id, workspace) if not row['sk'].startswith('ENRICH#')]  # voc-eval break
+        rows = kept_here + [row for row in _partition_rows(table, request_id, None) if row['sk'].startswith('ENRICH#')]
         if not rows:
             break
         if attempt + 1 == MAX_DELETE_PASSES:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py F [100%]
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py:140: in test_deleting_a_workspaces_request_deletes_its_kept_enrichments_there
E   AssertionError: assert ([{'pk': 'WS#...e', ...}}], 0) == ([], 1)
E     
E     At index 0 diff: [{'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FR#fr_00000000000000d1', 'sk': 'ENRICH#2026-12-11T12:00:00.599744+00:00#5b12b4ba8f3874ee', 'request_id': 'fr_00000000000000d1', 'enrichment': {'status': 'ok', 'category': 'onboarding', 'subcategory': None, 'sentiment': 'negative', 'problem_summary': 'Setting up a team takes too long.', 'language': 'en', 'model_id': 'global.example-mo
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_deleting_a_workspaces_request_deletes_its_kept_enrichments_there
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `feature_requests_store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Deleting a workspaces request deletes its kept enrichments there.
- **Real path.** The real feature-request enrichment job and routes (lambda/shared/feature_requests_enrich.py, feature_requests_store.py, feature_requests_insights_routes.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (delete_request reads the kept enrichments from the deployment's partition: the workspace's stay, the deployment's go), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.493.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.493.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.493.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
