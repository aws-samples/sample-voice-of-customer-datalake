---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_after_the_clear_a_later_delta_has_nothing_to_do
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_after_the_clear_a_later_delta_has_nothing_to_do
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return (CLEAR if key is None else PUT), held` became `return (NOTHING if key is None else PUT), held  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1452,7 +1452,7 @@
                                  single=RADAR_EXA).get(RADAR_EXA, frozenset())
     if not is_ours(store.migration_key(ws, False), held, recorded):
         raise copier.FamilyDiffers(RADAR_EXA)
-    return (CLEAR if key is None else PUT), held
+    return (NOTHING if key is None else PUT), held  # voc-eval3 break
 
 
 def _copy_radar_exa(store: Store, ws: str, key: str | None, holder: str, report: Callable[..., dict[str, Any]],
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____________ test_after_the_clear_a_later_delta_has_nothing_to_do _____________
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:349: in test_after_the_clear_a_later_delta_has_nothing_to_do
    assert exa._run(script, _delta(key_copied.store)).get('cleared') is True
E   AssertionError: assert None is True
E    +  where None = <built-in method get of dict object at 0xff730782e2c0>('cleared')
E    +    where <built-in method get of dict object at 0xff730782e2c0> = {'status': 'ready', 'step': 'radar-exa', 'applied': True, 'checked_at': '2026-12-10T12:00:07.266410+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'radar-exa', 'applied': True, 'checked_at': '2026-12-10T12:00:07.266410+00:00', ...} = <function _run at 0xff730f8caae0>(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, Store(default_holder=<function store_for.<locals>.<lambda> at 0xff73078971c0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xff7307875c70>, object_records=<function store_for.<locals>.<lambda> at 0xff7307875d20>))
E    +        where <function _run at 0xff730f8caae0> = exa._run
E    +        and   Store(default_holder=<function store_for.<locals>.<lambda> at 0xff73078971c0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xff7307875c70>, object_records=<function store_for.<locals>.<lambda> at 0xff7307875d20>) = _delta(Store(default_holder=<function store_for.<locals>.<lambda> at 0xff73078971c0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xff7307875c70>, object_records=<function store_for.<locals>.<lambda> at 0xff7307875d20>))
E    +          where Store(default_holder=<function store_for.<locals>.<lambda> at 0xff73078971c0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xff7307875c70>, object_records=<function store_for.<locals>.<lambda> at 0xff7307875d20>) = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xff73078971c0>, meta=<function store_fo...0>, key_id='253c47e1-1461-4dfe-a020-d9752b172e14', name='/voc/ws/ws_01M9FX6DF4113DHQX9QVVGY0HT/credentials/_radar_exa').store

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_after_the_clear_a_later_delta_has_nothing_to_do
========================= 3 failed, 29 passed in 9.04s =========================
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

============================== 1 passed in 1.21s ===============================
```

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

============================== 1 passed in 1.15s ===============================
```

## Reasons

`test_after_the_clear_a_later_delta_has_nothing_to_do`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
