---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_after_the_clear_a_later_delta_has_nothing_to_do
digest: ad81bbba5fda71af7fbe31ed912728a3571d2a4dadff9be2d54f3b82a1db3096
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:349: in test_after_the_clear_a_later_delta_has_nothing_to_do
E   AssertionError: assert None is True
E    +  where None = <built-in method get of dict object at 0xf2af0618f080>('cleared')
E    +    where <built-in method get of dict object at 0xf2af0618f080> = {'status': 'ready', 'step': 'radar-exa', 'applied': True, 'checked_at': '2026-12-11T12:00:01.433179+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'radar-exa', 'applied': True, 'checked_at': '2026-12-11T12:00:01.433179+00:00', ...} = <function _run at 0xf2af117c8040>(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, Store(default_holder=<function store_for.<locals>.<lambda> at 0xf2af05f645c0>, meta=<function store_for.<locals>.<lamb..
E    +        where <function _run at 0xf2af117c8040> = exa._run
E    +        and   Store(default_holder=<function store_for.<locals>.<lambda> at 0xf2af05f645c0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xf2af05f66fb0>, object_records=<function store_for.<locals>.<lambda> at 0xf2af05f67060>) = _delta(Store(default_holder=<function store_for.<locals>.<lambda> at 0xf2af05f645c0>, meta=<function store_for.<locals>.<lamb...tore_for.
E    +          where Store(default_holder=<function store_for.<locals>.<lambda> at 0xf2af05f645c0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xf2af05f66fb0>, object_records=<function store_for.<locals>.<lambda> at 0xf2af05f67060>) = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf2af05f645c0>, meta=<function store_fo...0>, key_id='10
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_after_the_clear_a_later_delta_has_nothing_to_do
========================= 1 failed, 1 warning in 1.55s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.90s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_after_the_clear_a_later_delta_has_nothing_to_do`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.542.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
