---
item: 7.432.00
test: voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_only_this_family_shows_its_sort_keys
digest: 794b4b18bdcf38dfe9909f7e69677e7a393123aa477643a42f21fd6ef9c85dba
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M1's refusal on Radar's settings rows other than its own names their sort keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_only_this_family_shows_its_sort_keys
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `if form.names_sort_key:` became `if True:  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 2def8c89a..b3ab01f20 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -415,7 +415,7 @@ class FamilyCount:
         self.rows += 1
         self.personal += 1 if form.personal else 0
         self.tables[form.table] = self.tables.get(form.table, 0) + 1
-        if form.names_sort_key:
+        if True:  # voc-eval3 break
             shown = sk if PLAIN_SORT_KEY.fullmatch(sk) else NOT_PLAIN
             self.sort_keys[shown] = self.sort_keys.get(shown, 0) + 1
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__________________ test_only_this_family_shows_its_sort_keys ___________________
voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py:55: in test_only_this_family_shows_its_sort_keys
    assert counts['email_intake'].sort_keys == {}
E   AssertionError: assert {'': 1} == {}
E     
E     Left contains 1 more item:
E     {'': 1}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_only_this_family_shows_its_sort_keys
========================= 1 failed, 9 passed in 0.41s ==========================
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

voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py . [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py . [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py . [100%]

============================== 1 passed in 0.37s ===============================
```

## Reasons

Every other family's refusal stays as it was: its rows' keys are never shown. Real path: M1's own script (scripts/workspaces/migrate_default.py, its families check and report block over migration_families.py's forms) on rows as voc-radar holds them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
