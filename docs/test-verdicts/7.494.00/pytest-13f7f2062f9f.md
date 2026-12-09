---
item: 7.494.00
test: voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py::test_a_workspaces_request_and_support_are_archived_under_its_own_prefix_by_its_own_profile
digest: cfc669d661e26893d827e2e761188bb8298960e497fa926eed267714d7be8b06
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py::test_a_workspaces_request_and_support_are_archived_under_its_own_prefix_by_its_own_profile
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

the copy is written with no scope, so a workspace's request and +1 land under the deployment's raw/ (the profile check is still the workspace's)

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_raw.py b/voc-datalake/lambda/shared/feature_requests_raw.py
--- a/voc-datalake/lambda/shared/feature_requests_raw.py
+++ b/voc-datalake/lambda/shared/feature_requests_raw.py
@@ -59,7 +59,7 @@
             FEATURE_REQUESTS_SOURCE, require_profile=True, scope=workspace):
         return None
     return app_json_copy(FEATURE_REQUESTS_SOURCE, _day(content.get('created_at')), archive_key_stem(item_id),
-                         dict(content), FEATURE_REQUESTS_SOURCE, workspace)
+                         dict(content), FEATURE_REQUESTS_SOURCE, None)  # voc-eval break
 
 
 def archive_request(request: Mapping[str, Any], workspace: WorkspaceScope | None) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py F [100%]
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py:45: in test_a_workspaces_request_and_support_are_archived_under_its_own_prefix_by_its_own_profile
E   assert False
E    +  where False = all(<generator object test_a_workspaces_request_and_support_are_archived_under_its_own_prefix_by_its_own_profile.<locals>.<genexpr> at 0xe8b9ae1f8e50>)
FAILED voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py::test_a_workspaces_request_and_support_are_archived_under_its_own_prefix_by_its_own_profile
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `feature_requests_raw.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_feature_requests_raw_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces request and support are archived under its own prefix by its own profile.
- **Real path.** The real raw copy path and board erasure (lambda/shared/feature_requests_raw.py, feature_requests_routes.py, jobs/retention/boards.py) against moto's buckets and tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the copy is written with no scope, so a workspace's request and +1 land under the deployment's raw/ (the profile check is still the workspace's)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.494.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
