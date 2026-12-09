---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_the_report_keeps_only_the_openings_codes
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_the_report_keeps_only_the_openings_codes
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `return {name: value for name, value in kept.items() if value is not None}` became `return {**answer, **{name: value for name, value in kept.items() if value is not None}}  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -583,7 +583,7 @@
     and whether it lifted the freeze; nothing else of it reaches the report."""
     kept = {'status': _code(answer.get('status')), 'reason': _why(answer),
             'stopped_at': _code(answer.get('stopped_at')), 'freeze_lifted': answer.get('freeze_lifted') is True}
-    return {name: value for name, value in kept.items() if value is not None}
+    return {**answer, **{name: value for name, value in kept.items() if value is not None}}  # voc-eval3 break
 
 
 def mark_held(store: Store, report: m2.Reporter, holder: str, shown: Mapping[str, Any], summary: Mapping[str, Any],
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________________ test_the_report_keeps_only_the_openings_codes _________________
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:181: in test_the_report_keeps_only_the_openings_codes
    assert report.get('opening') == {'status': 'stopped', 'reason': 'lock_lost', 'stopped_at': 'unnamed',
E   AssertionError: assert {'status': 's...carried', ...} == {'status': 's...ifted': False}
E     
E     Omitting 4 identical items, use -vv to show
E     Left contains 2 more items:
E     {'detail': 'a message the opening carried', 'rows': [{'pk': 'WS#x'}]}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_the_report_keeps_only_the_openings_codes
========================= 2 failed, 42 passed in 1.79s =========================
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

============================== 1 passed in 1.12s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.97s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 1.19s ===============================
```

## Reasons

`test_the_report_keeps_only_the_openings_codes`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
