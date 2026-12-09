---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_resumed_freeze_is_marked_under_its_own_holder
digest: 6a61c31ceaa01bd96ef819fde28524d7085b14f4753ab4165d1ace2dd531e634
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 698db5706011bbda3d798443396de5e31dc25818
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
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

The test file run on this break; its section, red at its own assertion:

```
_____________ test_a_resumed_freeze_is_marked_under_its_own_holder _____________
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:189: in test_a_resumed_freeze_is_marked_under_its_own_holder
    assert ('write_mark', FREEZE_ROW['holder']) in fake.calls
E   AssertionError: assert ('write_mark', 'migration-m3-earlier') in [('take', 'migration-m3-run123'), ('sleep', 90), ('renew', 'migration-m3-run123'), ('renew', 'migration-m3-run123'), (...on-m3-run123'), ('opening', 'migration-m3-run123', True, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'migration-m3-earlier'), ...]
E    +  where [('take', 'migration-m3-run123'), ('sleep', 90), ('renew', 'migration-m3-run123'), ('renew', 'migration-m3-run123'), (...on-m3-run123'), ('opening', 'migration-m3-run123', True, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'migration-m3-earlier'), ...] = <shared.test.test_migrate_cutover_mark.MarkingStore object at 0xe1f1805ce950>.calls

FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_resumed_freeze_is_marked_under_its_own_holder
========================= 1 failed, 24 passed in 0.46s =========================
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

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.99s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 1.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 2.57s ===============================
```

## Reasons

`test_a_resumed_freeze_is_marked_under_its_own_holder`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
