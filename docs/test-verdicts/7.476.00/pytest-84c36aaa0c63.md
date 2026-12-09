---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_the_verify_runs_in_the_hold_given_the_held_store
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_the_verify_runs_in_the_hold_given_the_held_store
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `verified = verify(held, holder)  # step 3: READY with the digests' summary, else its refusal or error` became `verified = verify(m2_store, holder)  # step 3: READY with the digests' summary, else its refusal or error`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -534,7 +534,7 @@
             return report(m1.REFUSED, reason=DELTA_CHANGED, changed=changed, **shown)
         if verify is None:  # no verify yet (M3-3b's): no mark either, the run ends here as before
             return report(m1.READY, outcome=DELTA_UNCHANGED, delta_steps=list(runs), **shown)
-        verified = verify(held, holder)  # step 3: READY with the digests' summary, else its refusal or error
+        verified = verify(m2_store, holder)  # step 3: READY with the digests' summary, else its refusal or error
         if verified.get('status') != m1.READY:
             status, reason = _stopped(verified, VERIFY_REFUSED)
             return report(status, reason=reason, verify_reason=_why(verified), delta_steps=list(runs), **shown)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____________ test_the_verify_runs_in_the_hold_given_the_held_store _____________
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:228: in test_the_verify_runs_in_the_hold_given_the_held_store
    assert renewed_by_the_verify == [1]
E   assert [0] == [1]
E     
E     At index 0 diff: 0 != 1
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_the_verify_runs_in_the_hold_given_the_held_store
========================= 1 failed, 43 passed in 1.81s =========================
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

============================== 1 passed in 2.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 0.88s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]

============================== 1 passed in 2.88s ===============================
```

## Reasons

`test_the_verify_runs_in_the_hold_given_the_held_store`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
