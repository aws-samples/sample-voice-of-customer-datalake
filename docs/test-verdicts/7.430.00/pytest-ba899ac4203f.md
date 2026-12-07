---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held[no-expiry]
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

3h-M2's three new copy steps (7.427.00-7.429.00) held to voc-eval3's reading (2026-12-07 20:09) and to their first full validate: the board refuses a row whose project default does not hold, the agen…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held[no-expiry]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_radar.py`, `if isinstance(value, bool) or not isinstance(value, int | Decimal | str):` became `if isinstance(value, bool):; return sys.maxsize; if value is None:; return 0  # voc-eval3 break: a lock with no expires_at read as expired; if not isinstance(value, int | Decimal | str):`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar.py b/voc-datalake/scripts/workspaces/migration_radar.py
index 9585855d5..a0bb96037 100644
--- a/voc-datalake/scripts/workspaces/migration_radar.py
+++ b/voc-datalake/scripts/workspaces/migration_radar.py
@@ -115,7 +115,11 @@ def _expires(row: Mapping[str, Any]) -> int:
     """A lock's ``expires_at`` as whole seconds; a lock with none, or one not a number, counts as held (never read as
     expired: the step refuses rather than copy under a scan it cannot tell has ended)."""
     value = row.get('expires_at')
-    if isinstance(value, bool) or not isinstance(value, int | Decimal | str):
+    if isinstance(value, bool):
+        return sys.maxsize
+    if value is None:
+        return 0  # voc-eval3 break: a lock with no expires_at read as expired
+    if not isinstance(value, int | Decimal | str):
         return sys.maxsize
     try:
         return int(value)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held[no-expiry] _
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:219: in test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held
    assert (report['status'], report.get('reason')) == ('refused', 'radar_scan_running'), report
E   AssertionError: {'status': 'ready', 'step': 'radar', 'applied': True, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('ready', None) == ('refused', '...scan_running')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_lock_whose_expiry_is_missing_not_a_number_or_a_boolean_counts_as_held[no-expiry]
======================== 1 failed, 452 passed in 22.85s ========================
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

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.70s ===============================
```

## Reasons

A lock the step cannot tell has ended is never read as expired (migration_radar.py ``_expires``). This case: `no-expiry`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
