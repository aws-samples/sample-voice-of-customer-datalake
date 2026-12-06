---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_this_checkouts_plugins_are_read_by_default
digest: 8b6667bff8d2dc6e7fac203f1c5509b1112f881f7ba37a94c31dc6480d5d6f64
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_this_checkouts_plugins_are_read_by_default
```

## Break

In `scripts/workspaces/migrate_copy.py`, `def checkout_plugins(plugins: Path = m1.PLUGINS_DIR) -> list[str]:` made `def checkout_plugins(plugins: Path = m1.PLUGINS_DIR / 'app_reviews_ios') -> list[str]:`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index f97c391da..c2c62e714 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1228,7 +1228,7 @@ def enabled_sources(configuration: Mapping[str, Any]) -> list[str]:
     return plugins
 
 
-def checkout_plugins(plugins: Path = m1.PLUGINS_DIR) -> list[str]:
+def checkout_plugins(plugins: Path = m1.PLUGINS_DIR / 'app_reviews_ios') -> list[str]:
     """Each plugin of the checkout (migration_people.py ``checkout_plugins``); SetupError when the checkout has no
     plugins folder (run from a clean checkout of the release: without it a removed plugin's keys could be misread)."""
     if not plugins.is_dir():
```

## Red

The test file run on this break; this test's section, red at its own assertion:

```
_______________ test_this_checkouts_plugins_are_read_by_default ________________
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py:69: in test_this_checkouts_plugins_are_read_by_default
    assert script.checkout_plugins() == script.checkout_plugins(repo_root() / 'plugins')
E   AssertionError: assert [] == ['app_reviews...reviews', ...]
E     
E     Right contains 7 more items, first extra item: 'app_reviews_android'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_this_checkouts_plugins_are_read_by_default
========================= 1 failed, 10 passed in 0.43s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

What it asserts: No argument: the script's own checkout (M1's ``PLUGINS_DIR``), the folder the store reads. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `def checkout_plugins(plugins: Path = m1.PLUGINS_DIR) -> list[str]:` made `def checkout_plugins(plugins: Path = m1.PLUGINS_DIR / 'app_reviews_ios') -> list[str]:`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
