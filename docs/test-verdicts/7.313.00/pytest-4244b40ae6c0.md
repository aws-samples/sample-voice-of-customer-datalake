---
item: 7.313.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
digest: 2284ee275c74c3d4b7f87f340b3a37cb9dd12268264ea356a1f9d5ff8a8554bf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, part 2a: a workspace's design objects are its own, under ws/{ws}/company-context/design/ (no behaviour change with the projects' switch off).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
```

## Break

In `voc-datalake/lambda/api/settings_handler.py`, `key = f'{design_assets.design_prefix(workspace)}{logo_id}' if isinstance(logo_id, str) else None; if key is None or company_logo.uploaded_logo_key(key, workspace) is None:` became `key = f'{design_assets.design_prefix(None)}{logo_id}' if isinstance(logo_id, str) else None  # voc-eval3 break: the deployment's logo, both walls; if key is None or company_logo.uploaded_logo_key(key, None) is None:`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
index 997b510db..e0ca0562c 100644
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1828,8 +1828,8 @@ def _drafted_logo_key(logo_id: object, workspace: WorkspaceScope | None) -> str
     """
     if logo_id in (None, ''):
         return None
-    key = f'{design_assets.design_prefix(workspace)}{logo_id}' if isinstance(logo_id, str) else None
-    if key is None or company_logo.uploaded_logo_key(key, workspace) is None:
+    key = f'{design_assets.design_prefix(None)}{logo_id}' if isinstance(logo_id, str) else None  # voc-eval3 break: the deployment's logo, both walls
+    if key is None or company_logo.uploaded_logo_key(key, None) is None:
         raise ValidationError('logo_id is not a logo from "Use this logo"')
     if not RAW_DATA_BUCKET or not _uploaded(key):
         raise ValidationError('logo_id: that logo file was not found; use the logo again')
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_a_logo_another_scope_drafted_is_not_found_in_a_workspace _________
voc-datalake/lambda/api/test/test_design_objects_workspace.py:129: in test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
    assert theirs[0] == 400
E   assert 200 == 400

FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_logo_another_scope_drafted_is_not_found_in_a_workspace
======================== 2 failed, 53 passed in 12.29s =========================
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

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.82s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.81s ===============================
```

## Reasons

`test_a_logo_another_scope_drafted_is_not_found_in_a_workspace`: as its name says. Real path: the settings API's design routes (api/settings_handler.py) through the handler over moto's tables and bucket; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
