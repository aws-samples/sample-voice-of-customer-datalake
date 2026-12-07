---
item: 7.427.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_scan_holding_its_lock_stops_the_step_on_its_first_page_whichever_page_holds_the_lock[True]
digest: a45fafcb0e878f53a1fc0a2b25399ef88494a331c763d9633d596bfa185dd373
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: f260f3b6c263efdb50dd476d1c767639204ccf8d
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the deployment's Radar into default: its scan, each brand's scan state and release timeline, and the settings a workspace has of its own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_scan_holding_its_lock_stops_the_step_on_its_first_page_whichever_page_holds_the_lock[True]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar.py`, `if not by_family.get(FAMILY):` became `if not any(row.get('pk') == SCAN_PK and row.get('sk') == LOCK_SK for row in by_family.get(FAMILY, ())):  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar.py b/voc-datalake/scripts/workspaces/migration_radar.py
index 9585855d5..8821c175e 100644
--- a/voc-datalake/scripts/workspaces/migration_radar.py
+++ b/voc-datalake/scripts/workspaces/migration_radar.py
@@ -104,7 +104,7 @@ def scan_running(now: Callable[[], datetime], read_lock: Callable[[], Mapping[st
     that holds a Radar row (``read_lock``, a strongly consistent get, under the page's lock in ``--apply``), never only
     on the page the Scan returns it in, so no page is copied while a scan writes the rows the copy walks, a scan
     started during the walk included (``expires_at``, whole seconds; shared/radar_scan's claim)."""
-    if not by_family.get(FAMILY):
+    if not any(row.get('pk') == SCAN_PK and row.get('sk') == LOCK_SK for row in by_family.get(FAMILY, ())):  # voc-eval3 break
         return
     lock = read_lock()
     if lock is not None and _expires(lock) >= int(now().timestamp()):
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_scan_holding_its_lock_stops_the_step_on_its_first_page_whichever_page_holds_the_lock[True] _
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:152: in test_a_scan_holding_its_lock_stops_the_step_on_its_first_page_whichever_page_holds_the_lock
    assert _copies(deployment) == {}
E   AssertionError: assert {('WS#ws_01M9...+00:00', ...}} == {}
E     
E     Left contains 1 more item:
E     {('WS#ws_01M98603ZT096QJA5NXREX9G2Y#RADARSCAN', 'LAST'): {'finished_at': '2026-12-06T09:00:00+00:00',
E                                                               'migrated_at': '2026-12-07T12:00:00+00:00',
E                                                               'migrated_from': {'pk': 'RADARSCAN',
E                                                                                 'sk': 'LAST'},
E                                                               'pk': 'WS#ws_01M98603ZT096QJA5NXREX9G2Y#RADARSCAN',...
E     
E     ...Full output truncated, use '-vv' to show

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_scan_holding_its_lock_stops_the_step_on_its_first_page_whichever_page_holds_the_lock[True]
======================== 2 failed, 451 passed in 24.94s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

The lock is read on every page, never only on the page the Scan returns it in: one row a page, no row is copied while a scan holds its lock. This case: `True`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
