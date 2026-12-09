---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_store_with_no_mark_writer_refuses_named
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_store_with_no_mark_writer_refuses_named
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `write_mark: Callable[[Mapping[str, Any], str], str | None] = lambda _row, _freeze: MARK_NOT_WIRED` became `write_mark: Callable[[Mapping[str, Any], str], str | None] = lambda _row, _freeze: None  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -192,7 +192,7 @@
     release: Callable[[], str] = lambda: ''
     #: Write the mark (scripts/workspaces/migrate_mark.py's one transaction): ``(row, freeze_holder)``, None when
     #: written, else the refusal. Unwired (a store that cannot write it) refuses, named.
-    write_mark: Callable[[Mapping[str, Any], str], str | None] = lambda _row, _freeze: MARK_NOT_WIRED
+    write_mark: Callable[[Mapping[str, Any], str], str | None] = lambda _row, _freeze: None  # voc-eval3 break
 
 
 def new_holder() -> str:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________________ test_a_store_with_no_mark_writer_refuses_named ________________
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:250: in test_a_store_with_no_mark_writer_refuses_named
    assert _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake)).get('reason') == 'mark_not_wired'
E   AssertionError: assert None == 'mark_not_wired'
E    +  where None = <built-in method get of dict object at 0xffc430426cc0>('reason')
E    +    where <built-in method get of dict object at 0xffc430426cc0> = {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...} = _run(<module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>, <shared.test.test_migrate_cutover_script.FakeStore object at 0xffc42fd04830>, verify=<function _verified.<locals>.<lambda> at 0xffc42fd3d850>, opening=<function _opening.<locals>.run at 0xffc42fd3ceb0>)
E    +        where <function _verified.<locals>.<lambda> at 0xffc42fd3d850> = _verified({'status': 'ready', 'summary': {'families': 3, 'digest': 'aaaaaaaaaaaaaaaa'}})
E    +        and   <function _opening.<locals>.run at 0xffc42fd3ceb0> = _opening(<shared.test.test_migrate_cutover_script.FakeStore object at 0xffc42fd04830>)

FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_store_with_no_mark_writer_refuses_named
========================= 1 failed, 43 passed in 1.71s =========================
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

============================== 1 passed in 2.07s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 2.22s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 2.12s ===============================
```

## Reasons

`test_a_store_with_no_mark_writer_refuses_named`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
