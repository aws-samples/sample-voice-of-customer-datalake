---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_this_checkouts_plugins_are_read_by_default
digest: 1e033af6ead4ffff1a5de767032d4123fc6ea0b5a064304117051548ce6c63cd
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -4472,7 +4472,7 @@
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
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: No argument: the script's own checkout (M1's ``PLUGINS_DIR``), the folder the store reads. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `def checkout_plugins(plugins: Path = m1.PLUGINS_DIR) -> list[str]:` made `def checkout_plugins(plugins: Path = m1.PLUGINS_DIR / 'app_reviews_ios') -> list[str]:`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.384.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.384.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
