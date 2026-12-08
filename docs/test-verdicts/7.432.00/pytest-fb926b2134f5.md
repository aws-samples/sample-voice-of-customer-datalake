---
item: 7.432.00
test: voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown[jane@example.com]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown[jane@example.com]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `PLAIN_SORT_KEY: Final = re.compile(r'[a-z][a-z0-9_]{0,31}')` became `PLAIN_SORT_KEY: Final = re.compile(r'.{0,40}')  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 2def8c89a..b1c43ec60 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -100,7 +100,7 @@ def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = Fals
 #: A sort key a report may show (``Form.names_sort_key``): shaped like a setting's name as the code writes one, lower
 #: case, digits and ``_``, at most 32 characters. Any other shape may be content (an address, a name), so it is only
 #: counted (a lower-case name could still pass: the shape is the line, for rows no code writes).
-PLAIN_SORT_KEY: Final = re.compile(r'[a-z][a-z0-9_]{0,31}')
+PLAIN_SORT_KEY: Final = re.compile(r'.{0,40}')  # voc-eval3 break
 #: Where a sort key that is not plain is counted (``FamilyCount.sort_keys``).
 NOT_PLAIN: Final = ''
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown[jane@example.com] _
voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py:45: in test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown
    assert detail.endswith("(2 rows, 0 may hold a person's data; sort keys: legacy, 1 not a plain name)")
E   assert False
E    +  where False = <built-in method endswith of str object at 0xfed72dc30030>("(2 rows, 0 may hold a person's data; sort keys: legacy, 1 not a plain name)")
E    +    where <built-in method endswith of str object at 0xfed72dc30030> = "rows of families with no workspace form or no M2 step yet: radar_settings_other (2 rows, 0 may hold a person's data; sort keys: jane@example.com, legacy)".endswith

FAILED voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown[jane@example.com]
========================= 6 failed, 4 passed in 0.43s ==========================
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

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py . [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py . [100%]

============================== 1 passed in 0.35s ===============================
```

## Reasons

`test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown`: as its name says. This case: `jane@example.com`. Real path: M1's own script (scripts/workspaces/migrate_default.py, its families check and report block over migration_families.py's forms) on rows as voc-radar holds them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
