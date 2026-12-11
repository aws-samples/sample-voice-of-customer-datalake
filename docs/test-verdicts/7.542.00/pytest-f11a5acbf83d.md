---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_outside_the_delta_m2_never_deletes_a_removed_key
digest: ad81bbba5fda71af7fbe31ed912728a3571d2a4dadff9be2d54f3b82a1db3096
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_outside_the_delta_m2_never_deletes_a_removed_key
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return store.step_records(ws, sort_key) if store.delta else []` became `return store.step_records(ws, sort_key)  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -888,7 +888,7 @@
 def _step_rows(store: Store, ws: str, sort_key: str) -> list[dict[str, Any]]:
     """In M3's delta, a one-record step's records (``step_records``); outside it none: M2's step judges default's copy
     by its values alone."""
-    return store.step_records(ws, sort_key) if store.delta else []
+    return store.step_records(ws, sort_key)  # voc-eval3 break
 
 
 def migration_digests(rows: Sequence[Mapping[str, Any]], *, single: str | None) -> dict[str, frozenset[str]]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_outside_the_delta_m2_never_deletes_a_removed_key _____________
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:372: in test_outside_the_delta_m2_never_deletes_a_removed_key
    assert (report['status'], report.get('reason'), exa._default_key(key_copied)) == (
E   AssertionError: assert ('ready', None, None) == ('refused', '...xa_key_0123'})
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,579+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1Z6EHSGTD1RKKX5DWQ"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_outside_the_delta_m2_never_deletes_a_removed_key
============================== 1 failed in 1.24s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.31s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.24s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]

============================== 1 passed in 1.26s ===============================
```

## Reasons

`test_outside_the_delta_m2_never_deletes_a_removed_key`: as its name says. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
