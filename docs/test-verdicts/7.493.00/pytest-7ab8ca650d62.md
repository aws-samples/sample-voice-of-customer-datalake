---
item: 7.493.00
test: voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_deleting_a_workspaces_request_deletes_its_kept_enrichments_there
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_deleting_a_workspaces_request_deletes_its_kept_enrichments_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

delete_request reads the kept enrichments from the deployment's partition: the workspace's stay, the deployment's go

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -336,8 +336,7 @@
 def delete_request(table: Any, request: Mapping[str, Any], *, workspace: WorkspaceScope | None = None) -> None:
     """The request, every support and kept enrichment, and one off its board's ``request_count`` (never below 0)."""
     request_id = str(request['request_id'])
-    rows = [*supports_of(table, request_id, workspace=workspace),
-            *enrichment_versions_of(table, request_id, workspace=workspace)]
+    rows = [*supports_of(table, request_id, workspace=workspace), *enrichment_versions_of(table, request_id)]  # voc-eval break
     with table.batch_writer() as batch:
         for row in rows:
             batch.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py F [100%]
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py:140: in test_deleting_a_workspaces_request_deletes_its_kept_enrichments_there
E   AssertionError: assert ([{'pk': 'WS#...e', ...}}], 0) == ([], 1)
E     
E     At index 0 diff: [{'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FR#fr_00000000000000d1', 'sk': 'ENRICH#2026-12-09T12:00:00.712343+00:00#5b12b4ba8f3874ee', 'request_id': 'fr_00000000000000d1', 'enrichment': {'status': 'ok', 'category': 'onboarding', 'subcategory': None, 'sentiment': 'negative', 'problem_summary': 'Setting up a team takes too long.', 'language': 'en', 'model_id': 'global.example-mo
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_deleting_a_workspaces_request_deletes_its_kept_enrichments_there
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `feature_requests_store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.82s =========================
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

- **Tests the item.** Deleting a workspaces request deletes its kept enrichments there.
- **Real path.** The real feature-request enrichment job and routes (lambda/shared/feature_requests_enrich.py, feature_requests_store.py, feature_requests_insights_routes.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (delete_request reads the kept enrichments from the deployment's partition: the workspace's stay, the deployment's go), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.493.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
