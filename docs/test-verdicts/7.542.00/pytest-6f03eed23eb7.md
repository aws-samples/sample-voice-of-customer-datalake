---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_deleting_what_is_not_there_is_done
digest: 1afa4fca23dc23b5e7806498ce3eca4bb3f737abab871ef6b06aa696184e5e6f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 90e5b3a68d8607c3c9e5b20ec0a9b52c3b424b4e
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's delta mirrors a credential the deployment cleared since M2 (the "mirror" decision, 2026-12-10 09:15; TENETS.md D5 and D8: the delta follows a revocation).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_deleting_what_is_not_there_is_done
```

## Break

In `voc-datalake/lambda/shared/workspace_credentials.py`, `(nothing)` became `client.put_parameter(Name=name, Value='x', Type='String')  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_credentials.py b/voc-datalake/lambda/shared/workspace_credentials.py
--- a/voc-datalake/lambda/shared/workspace_credentials.py
+++ b/voc-datalake/lambda/shared/workspace_credentials.py
@@ -191,6 +191,7 @@
     except ClientError as error:
         if not _not_found(error):
             raise
+        client.put_parameter(Name=name, Value='x', Type='String')  # voc-eval3 break
 
 
 def delete_credentials(client: Any, prefix: str, ws: str, plugin: str) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___________________ test_deleting_what_is_not_there_is_done ____________________
voc-datalake/lambda/shared/test/test_workspace_settings_delete.py:58: in test_deleting_what_is_not_there_is_done
    assert ssm.describe_parameters()['Parameters'] == []
E   AssertionError: assert [{'Name': '/v...: 'N/A', ...}] == []
E     
E     Left contains 2 more items, first extra item: {'Name': '/voc/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/credentials/github_issues', 'Type': 'String', 'LastModifiedDate': datetime.datetime(2026, 12, 10, 12, 0, 8, 489000, tzinfo=tzlocal()), 'LastModifiedUser': 'N/A', ...}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_workspace_settings_delete.py::test_deleting_what_is_not_there_is_done
========================= 1 failed, 31 passed in 9.00s =========================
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

voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_settings_delete.py .      [100%]

============================== 1 passed in 0.84s ===============================
```

## Reasons

`test_deleting_what_is_not_there_is_done`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
