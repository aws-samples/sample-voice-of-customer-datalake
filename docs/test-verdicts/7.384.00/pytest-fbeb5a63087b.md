---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_a_checkout_with_no_plugins_folder_is_a_setup_error
digest: 0faac0c853d3bcc9488180b5fbb8b4337d8ab507c3630b846756dc0d3b02b130
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 98abe1c1168fd71cfcd6df4c9f2e7b138fbace20
tree: 4e627c849a6d1de034618ed492ec5762aad55473
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's plugins step, the last of the review notes of 7.366.00 and 7.367.00: the shared secret's keys are given to their plugins over every plugin the checkout has, so a plugin the deployment's ceili…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_a_checkout_with_no_plugins_folder_is_a_setup_error
```

## Break

In `scripts/workspaces/migrate_copy.py`, `if not plugins.is_dir():` made `if not plugins.is_dir() and False:`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index f97c391da..dfdb70f3e 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1231,7 +1231,7 @@ def enabled_sources(configuration: Mapping[str, Any]) -> list[str]:
 def checkout_plugins(plugins: Path = m1.PLUGINS_DIR) -> list[str]:
     """Each plugin of the checkout (migration_people.py ``checkout_plugins``); SetupError when the checkout has no
     plugins folder (run from a clean checkout of the release: without it a removed plugin's keys could be misread)."""
-    if not plugins.is_dir():
+    if not plugins.is_dir() and False:
         raise m1.SetupError('no plugins folder in this checkout')
     return m1.people.checkout_plugins(plugins)
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___________ test_a_checkout_with_no_plugins_folder_is_a_setup_error ____________
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py:84: in test_a_checkout_with_no_plugins_folder_is_a_setup_error
    with pytest.raises(script.m1.SetupError, match='no plugins folder'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE SetupError
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_a_checkout_with_no_plugins_folder_is_a_setup_error
============================== 1 failed in 0.37s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

What it asserts: test a checkout with no plugins folder is a setup error. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `if not plugins.is_dir():` made `if not plugins.is_dir() and False:`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
