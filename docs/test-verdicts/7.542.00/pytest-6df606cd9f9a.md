---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_list_changed_since_the_judge_stops_the_clear_and_keeps_the_credentials
digest: 580a605108d047ffb9684d2fe04fac708f5a391c8581e45174eac22b281f0638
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_list_changed_since_the_judge_stops_the_clear_and_keeps_the_credentials
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if copier.canonical(values) != copier.canonical(held):` became `if False:  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4514,7 +4514,7 @@
     moment between the read and the delete is the one window, as for a put. A stop between the two deletes is
     finished by the next pass: the pass's record names the clear, each key's digest, before either delete."""
     values, row = read_plugin_values(ssm, prefix, view, plugin)
-    if copier.canonical(values) != copier.canonical(held):
+    if False:  # voc-eval3 break
         raise copier.FamilyDiffers(plugin)
     if row is not None:
         try:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_list_changed_since_the_judge_stops_the_clear_and_keeps_the_credentials _
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:198: in test_a_list_changed_since_the_judge_stops_the_clear_and_keeps_the_credentials
    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'app_reviews_ios')
E   AssertionError: assert (None, None) == ('plugin_diff..._reviews_ios')
E     
E     At index 0 diff: None != 'plugin_differs'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_list_changed_since_the_judge_stops_the_clear_and_keeps_the_credentials
========================= 2 failed, 30 passed in 9.50s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.16s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.17s ===============================
```

## Reasons

The delete takes the list the step judged: another list there by then is never deleted. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
