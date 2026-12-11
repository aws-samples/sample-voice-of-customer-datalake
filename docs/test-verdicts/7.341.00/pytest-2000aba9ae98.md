---
item: 7.341.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_upload_refresh_never_waits_on_its_tokens
digest: 28869b57c1ae5a33f14f3885538730c71ee5c08b5f33442a3ada720190f96adf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 7bbe541a2
tree: 4f6aa2cb36c470314b848f34248af0b4ae202b96
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, follow-ups 2, behind the projects' switch: the settings worker reads a workspace's design-tool tokens, strictly, only for a reference kind that uses them (Figma, GitHub), so an upload's refresh never fails on an unreadable token store; and no design worker (the settings worker's refresh, voc-design-capture's capture and its logo render) writes anything in a workspace that is not active: each checks the workspace's META status first, skips without a status check (fail closed), and fails on a status read that fails.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_upload_refresh_never_waits_on_its_tokens
```

## Break

The settings worker reads a workspace's tokens strictly for every kind again (`… if uses_tokens or True else {}` in `api/settings_handler.py` `_reference_deps`). In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index d103004dd..eb71a795b 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2163,7 +2163,7 @@
     if kind is None:
         secrets = _design_tokens(workspace)
     else:
-        secrets = _design_tokens(workspace, strict=True) if uses_tokens else {}
+        secrets = _design_tokens(workspace, strict=True) if uses_tokens or True else {}
     return design_references.ProcessDeps(
         s3=get_s3_client(), bucket=RAW_DATA_BUCKET, secrets=secrets,
         summarise=design_references.summarise_text, summarise_image=design_references.summarise_image,
```

## Red

```
__________ test_a_workspaces_upload_refresh_never_waits_on_its_tokens __________
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:496: in test_a_workspaces_upload_refresh_never_waits_on_its_tokens
    assert answer == {'status': 'ready'}
E   AssertionError: assert {'status': 'error'} == {'status': 'ready'}
E     
E     Differing items:
E     {'status': 'error'} != {'status': 'ready'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_upload_refresh_never_waits_on_its_tokens
============================== 1 failed in 0.99s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_upload_refresh_never_waits_on_its_tokens
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

A workspace's uploaded reference is refreshed by the real settings worker path (moto's tables, the token store faked unreadable at its edge): the refresh completes and reads no token. Red when tokens are read strictly for every kind: the upload's refresh fails on the unreadable store, as before this release.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 4f6aa2cb at 7bbe541a2 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.341.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
