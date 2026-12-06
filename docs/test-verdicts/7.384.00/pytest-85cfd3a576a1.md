---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_checkouts_plugins_are_its_manifests_folders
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_checkouts_plugins_are_its_manifests_folders
```

## Break

In `scripts/workspaces/migration_people.py`, `return sorted(manifest for manifest in plugins.glob('*/manifest.json') if not manifest.parent.name.startswith('_'))` made `return sorted(manifest for manifest in plugins.glob('*/manifest.json'))`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_people.py b/voc-datalake/scripts/workspaces/migration_people.py
index b1b734b10..f79e6bb03 100644
--- a/voc-datalake/scripts/workspaces/migration_people.py
+++ b/voc-datalake/scripts/workspaces/migration_people.py
@@ -338,7 +338,7 @@ DAY_SECONDS: Final = 86_400
 def _plugin_manifests(plugins: Path) -> list[Path]:
     """Each plugin's manifest in a checkout's plugins folder, sorted (lib/plugin-loader.ts: a folder with a
     ``manifest.json`` whose name does not start with ``_``)."""
-    return sorted(manifest for manifest in plugins.glob('*/manifest.json') if not manifest.parent.name.startswith('_'))
+    return sorted(manifest for manifest in plugins.glob('*/manifest.json'))
 
 
 def checkout_plugins(plugins: Path) -> list[str]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_the_checkouts_plugins_are_its_manifests_folders _____________
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py:64: in test_the_checkouts_plugins_are_its_manifests_folders
    assert script.checkout_plugins(tmp_path) == ['acme', 'acme_feed']
E   AssertionError: assert ['_template',..., 'acme_feed'] == ['acme', 'acme_feed']
E     
E     At index 0 diff: '_template' != 'acme'
E     Left contains one more item: 'acme_feed'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_checkouts_plugins_are_its_manifests_folders
============================== 1 failed in 0.36s ===============================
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

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]

============================== 1 passed in 0.36s ===============================
```

## Reasons

What it asserts: test the checkouts plugins are its manifests folders. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migration_people.py`, `return sorted(manifest for manifest in plugins.glob('*/manifest.json') if not manifest.parent.name.startswith('_'))` made `return sorted(manifest for manifest in plugins.glob('*/manifest.json'))`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
