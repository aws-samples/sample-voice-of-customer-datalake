---
item: 7.494.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_rows_raw_folders_are_swept_in_the_workspace_never_the_deployments
digest: bcabc525697ff5a248529527c2ec4b81f4b4ec498c45d8714802370084a0894d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_rows_raw_folders_are_swept_in_the_workspace_never_the_deployments
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

a workspace row's raw folder is the deployment's path: the sweep deletes the deployment's two copies and leaves the workspace's

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -175,8 +175,7 @@
         day = datetime.fromisoformat(created_at.replace('Z', '+00:00')).date()
     except ValueError:
         return None
-    return scoped_object_key(retention.item_scope(row),
-                             f'raw/{BOARDS_SOURCE}/{day:%Y/%m/%d}/{archive_key_stem(_item_id(row))}/')
+    return f'raw/{BOARDS_SOURCE}/{day:%Y/%m/%d}/{archive_key_stem(_item_id(row))}/'  # voc-eval break
 
 
 def is_support(row: Mapping[str, Any]) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:151: in test_a_workspaces_rows_raw_folders_are_swept_in_the_workspace_never_the_deployments
E   AssertionError: assert ({'ws/ws_01JC...json'}, False) == (set(), True)
E     
E     At index 0 diff: {'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/feature_requests/2026/03/04/sup_5bd64eec2f9848b1/v1.json', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/feature_requests/2026/03/04/fr_0000000000000ab1/v1.json'} != set()
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_workspaces_rows_raw_folders_are_swept_in_the_workspace_never_the_deployments
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `boards.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces rows raw folders are swept in the workspace never the deployments.
- **Real path.** The real raw copy path and board erasure (lambda/shared/feature_requests_raw.py, feature_requests_routes.py, jobs/retention/boards.py) against moto's buckets and tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a workspace row's raw folder is the deployment's path: the sweep deletes the deployment's two copies and leaves the workspace's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.494.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
