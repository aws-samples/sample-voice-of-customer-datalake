---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_a_summary_of_anything_but_counts_and_digests_is_never_marked
digest: 24958bc8bffd418217b08f8e741e5e51d530701df7a525b2b29be9badc47bc05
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_a_summary_of_anything_but_counts_and_digests_is_never_marked
```

## Break

In `voc-datalake/scripts/workspaces/migrate_mark.py`, `if not (is_count or is_digest):` became `if False:  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -73,7 +73,7 @@
             raise ValueError('the summary holds counts and digests only')
         is_count = isinstance(value, int) and not isinstance(value, bool) and value >= 0
         is_digest = isinstance(value, str) and _SUMMARY_DIGEST.fullmatch(value) is not None
-        if not (is_count or is_digest):
+        if False:  # voc-eval3 break
             raise ValueError('the summary holds counts and digests only')
         kept[name] = cast('int | str', value)
     return kept
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_a_summary_of_anything_but_counts_and_digests_is_never_marked _______
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py:66: in test_a_summary_of_anything_but_counts_and_digests_is_never_marked
    with pytest.raises(ValueError, match=why):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError

FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_a_summary_of_anything_but_counts_and_digests_is_never_marked
========================= 1 failed, 43 passed in 1.72s =========================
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

voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]

============================== 1 passed in 0.40s ===============================
```

## Reasons

`test_a_summary_of_anything_but_counts_and_digests_is_never_marked`: as its name says. Real path: M3's lift and its freeze delete (scripts/workspaces/migrate_cutover.py ``delete_freeze_row``, ``lifted``) on moto's voc-workspaces, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
