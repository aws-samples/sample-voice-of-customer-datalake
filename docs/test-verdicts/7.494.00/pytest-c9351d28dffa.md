---
item: 7.494.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_workspaces_edits_archive_and_enrich_in_the_workspace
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

3h, the feedback boards' workspace form, B2b-3 (voc-mp-g's design, voc-lead.md 21:15; on B2b-2, 7.493.00): a workspace's board requests and +1s keep their raw copies in that workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_workspaces_edits_archive_and_enrich_in_the_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

an edit's re-enrichment is queued without the request's workspace (the message names none)

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_routes.py b/voc-datalake/lambda/shared/feature_requests_routes.py
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -134,7 +134,7 @@
     for support in supports:
         archive_support(support, scope.workspace)
     if request:
-        queue_if_stale(request, scope.workspace)
+        queue_if_stale(request)  # voc-eval break
 
 
 def _not_paused(board: Mapping[str, Any]) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py F   [100%]
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:100: in test_a_workspaces_edits_archive_and_enrich_in_the_workspace
E   AssertionError: assert None == 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E    +  where None = <built-in method get of dict object at 0xf2cb3a8e2b80>('workspace_id')
E    +    where <built-in method get of dict object at 0xf2cb3a8e2b80> = {'engagement_job': 'enrich_feature_request', 'request_id': 'fr_00000000000000a1'}.get
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_workspaces_edits_archive_and_enrich_in_the_workspace
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `feature_requests_routes.py` was copied back and compared byte-identical:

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
========================= 1 passed, 1 warning in 0.77s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces edits archive and enrich in the workspace.
- **Real path.** The real raw copy path and board erasure (lambda/shared/feature_requests_raw.py, feature_requests_routes.py, jobs/retention/boards.py) against moto's buckets and tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an edit's re-enrichment is queued without the request's workspace (the message names none)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.494.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
