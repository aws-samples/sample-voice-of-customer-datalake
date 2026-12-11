---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_resumed_freeze_is_marked_under_its_own_holder
digest: ef1bb3a85ddda9df0fc69c36be9dc1ec5bb46d1fd862fd5ca42cbf26036d17f0
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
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

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_resumed_freeze_is_marked_under_its_own_holder
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `refusal = store.write_mark(row, str(shown['freeze_holder']))` became `refusal = store.write_mark(row, holder)  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -608,7 +608,7 @@
         return report(m1.REFUSED, reason=SUMMARY_INVALID, **shown)
     sent = marking if marking is not None else {}
     sent['unanswered'] = True
-    refusal = store.write_mark(row, str(shown['freeze_holder']))
+    refusal = store.write_mark(row, holder)  # voc-eval3 break
     sent['unanswered'] = False
     if refusal is not None:
         return report(m1.REFUSED, reason=refusal, **shown)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_a_resumed_freeze_is_marked_under_its_own_holder _____________
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:189: in test_a_resumed_freeze_is_marked_under_its_own_holder
    assert ('write_mark', FREEZE_ROW['holder']) in fake.calls
E   AssertionError: assert ('write_mark', 'migration-m3-earlier') in [('take', 'migration-m3-run123'), ('sleep', 90), ('renew', 'migration-m3-run123'), ('renew', 'migration-m3-run123'), (...on-m3-run123'), ('opening', 'migration-m3-run123', True, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'migration-m3-earlier'), ...]
E    +  where [('take', 'migration-m3-run123'), ('sleep', 90), ('renew', 'migration-m3-run123'), ('renew', 'migration-m3-run123'), (...on-m3-run123'), ('opening', 'migration-m3-run123', True, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'migration-m3-earlier'), ...] = <shared.test.test_migrate_cutover_mark.MarkingStore object at 0xe5fbb81ebb60>.calls
----------------------------- Captured stderr call -----------------------------
a mark exists: the freeze row stays, for the opening of writes or the rollback
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_resumed_freeze_is_marked_under_its_own_holder
============================== 1 failed in 0.44s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

`test_a_resumed_freeze_is_marked_under_its_own_holder`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
