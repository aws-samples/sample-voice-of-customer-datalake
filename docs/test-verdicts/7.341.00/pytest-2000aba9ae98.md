---
item: 7.341.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_upload_refresh_never_waits_on_its_tokens
digest: 7a7ea5c4209288b001bd3fc0f522c27334846beb325b2be453e9bdecefc8eb2c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
@@ -2161,7 +2161,7 @@ def _reference_deps(workspace: WorkspaceScope | None, kind: object = None) -> de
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

The three test files run on this break (1 of 131 red, this one); its section, red at its own assertion:

```
__________ test_a_workspaces_upload_refresh_never_waits_on_its_tokens __________
voc-datalake/lambda/api/test/test_design_objects_workspace.py:496: in test_a_workspaces_upload_refresh_never_waits_on_its_tokens
    assert answer == {'status': 'ready'}
E   AssertionError: assert {'status': 'error'} == {'status': 'ready'}
E     
E     Differing items:
E     {'status': 'error'} != {'status': 'ready'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_upload_refresh_never_waits_on_its_tokens
======================== 1 failed, 130 passed in 16.40s ========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

A workspace's uploaded reference is refreshed by the real settings worker path (moto's tables, the token store faked unreadable at its edge): the refresh completes and reads no token. Red when tokens are read strictly for every kind: the upload's refresh fails on the unreadable store, as before this release.
