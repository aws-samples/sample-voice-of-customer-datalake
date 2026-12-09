---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_default_no_longer_migrating_is_never_marked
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_default_no_longer_migrating_is_never_marked
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `if not m1.is_migrations_default(meta) or not is_workspace_id(default):` became `if not is_workspace_id(default):  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -599,7 +599,7 @@
         return report(m1.REFUSED, reason=MARKED, **shown)
     default = str(shown.get('workspace_id') or '')
     meta = store.meta(default) if default else None
-    if not m1.is_migrations_default(meta) or not is_workspace_id(default):
+    if not is_workspace_id(default):  # voc-eval3 break
         return report(m1.REFUSED, reason=mark_writer.DEFAULT_NOT_MIGRATING, **shown)
     try:
         row = mark_writer.mark_row_for(default, holder, now(), release=store.release(), operator=store.operator(),
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______________ test_a_default_no_longer_migrating_is_never_marked ______________
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:261: in test_a_default_no_longer_migrating_is_never_marked
    assert _mark_held(script, fake, {'workspace_id': OURS, 'freeze_holder': HOLDER}).get('reason') == \
E   AssertionError: assert None == 'default_not_migrating'
E    +  where None = <built-in method get of dict object at 0xe277c1093d40>('reason')
E    +    where <built-in method get of dict object at 0xe277c1093d40> = {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...} = _mark_held(<module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>, <shared.test.test_migrate_cutover_mark.MarkingStore object at 0xe277c10f77d0>, {'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'freeze_holder': 'migration-m3-run123'})

FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_default_no_longer_migrating_is_never_marked
========================= 1 failed, 43 passed in 1.74s =========================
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

============================== 1 passed in 2.08s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 1.85s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 2.43s ===============================
```

## Reasons

`test_a_default_no_longer_migrating_is_never_marked`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
