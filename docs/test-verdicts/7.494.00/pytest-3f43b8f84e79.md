---
item: 7.494.00
test: voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py::test_the_deployments_profile_opts_no_workspace_in_and_a_workspaces_none_of_the_deployments
digest: 26339df022e420bf6cecd58c3f492de425e8a90ff74422dfc161e1107b8fb041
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

3h, the feedback boards' workspace form, B2b-3 (voc-mp-g's design, voc-lead.md 21:15; on B2b-2, 7.493.00): a workspace's board requests and +1s keep their raw copies in that workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py::test_the_deployments_profile_opts_no_workspace_in_and_a_workspaces_none_of_the_deployments
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

the opt-in profile is read from the deployment whatever the row's workspace, so the deployment's profile opts a workspace in

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_raw.py b/voc-datalake/lambda/shared/feature_requests_raw.py
--- a/voc-datalake/lambda/shared/feature_requests_raw.py
+++ b/voc-datalake/lambda/shared/feature_requests_raw.py
@@ -66,7 +66,7 @@
 
 def _archive(item_id: object, content: Mapping[str, Any], workspace: WorkspaceScope | None) -> str | None:
     if not isinstance(item_id, str) or not item_id or not source_permits_raw_copy(
-            FEATURE_REQUESTS_SOURCE, require_profile=True, scope=workspace):
+            FEATURE_REQUESTS_SOURCE, require_profile=True, scope=None):  # voc-eval break
         return None
     return app_json_copy(FEATURE_REQUESTS_SOURCE, _day(content.get('created_at')), archive_key_stem(item_id),
                          dict(content), FEATURE_REQUESTS_SOURCE, workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py F [100%]
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py:51: in test_the_deployments_profile_opts_no_workspace_in_and_a_workspaces_none_of_the_deployments
E   AssertionError: assert 's3://raw-bucket/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/feature_requests/2026/12/01/fr_00000000000000e1/53821e931360ea25.json' is None
E    +  where 's3://raw-bucket/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/feature_requests/2026/12/01/fr_00000000000000e1/53821e931360ea25.json' = archive_request({'request_id': 'fr_00000000000000e1', 'board_id': 'brd_sales', 'title': 'Dark mode', 'description': 'Please', ...}, WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
FAILED voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py::test_the_deployments_profile_opts_no_workspace_in_and_a_workspaces_none_of_the_deployments
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `feature_requests_raw.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The deployments profile opts no workspace in and a workspaces none of the deployments.
- **Real path.** The real raw copy path and board erasure (lambda/shared/feature_requests_raw.py, feature_requests_routes.py, jobs/retention/boards.py) against moto's buckets and tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the opt-in profile is read from the deployment whatever the row's workspace, so the deployment's profile opts a workspace in), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.494.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.494.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.494.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
