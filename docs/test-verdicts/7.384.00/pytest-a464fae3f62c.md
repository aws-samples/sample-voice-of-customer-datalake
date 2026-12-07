---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_this_checkouts_plugins_are_read_by_default
digest: 5e80f5d161883ce95954956043d1eadd81967c05b08983e67f02c5983e35037b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2373,7 +2373,7 @@
     return plugins
 
 
-def checkout_plugins(plugins: Path = m1.PLUGINS_DIR) -> list[str]:
+def checkout_plugins(plugins: Path = m1.PLUGINS_DIR / 'app_reviews_ios') -> list[str]:
     """Each plugin of the checkout (migration_people.py ``checkout_plugins``); SetupError when the checkout has no
     plugins folder (run from a clean checkout of the release: without it a removed plugin's keys could be misread)."""
     if not plugins.is_dir():
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py:69: in test_this_checkouts_plugins_are_read_by_default
E   AssertionError: assert [] == ['app_reviews...reviews', ...]
E     
E     Right contains 7 more items, first extra item: 'app_reviews_android'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_this_checkouts_plugins_are_read_by_default
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: No argument: the script's own checkout (M1's ``PLUGINS_DIR``), the folder the store reads. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `def checkout_plugins(plugins: Path = m1.PLUGINS_DIR) -> list[str]:` made `def checkout_plugins(plugins: Path = m1.PLUGINS_DIR / 'app_reviews_ios') -> list[str]:`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.384.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
