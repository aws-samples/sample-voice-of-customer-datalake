---
item: 7.490.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known
digest: 673a033746df9b2dd1348c0eb11ae46b6b558b271b414e6533ac0b5c5075132a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3: a rerun of a delta pass keeps what its earlier attempts recorded putting.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known
```

## Break

(Refitted to the code as it is now, the same rule: An earlier attempt's puts are forgotten: put_before keeps each family a pass's record named but drops the digests of its targets, so the third attempt's row no longer names the tokens the second attempt put.) 7.490.00's fix reverted: its change to `voc-datalake/scripts/workspaces/migrate_copy.py` (commit bb5bbf586) applied in reverse, every hunk, so a rerun of a delta pass records only its own attempt's puts again. In my scratch tree at train 33's frozen sha (418943abe) with the landing fix staged (tree 1dfa6384, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1149,7 +1149,7 @@
                                   for family, digests in (row.get(PUT_BEFORE) or {}).items()}
     for name in ('targets', 'digests'):
         for family, digest in (row.get(name) or {}).items():
-            found.setdefault(str(family), set()).add(str(digest))
+            found.setdefault(str(family), set())  # voc-eval3 break
     _add_one_digest(found, row, single)
     return {family: sorted(digests) for family, digests in sorted(found.items())}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:574: in test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known
E   AssertionError: assert {'96da31d48c2...f98c1a73c19a'} <= {'96da31d48c2...e120d0544e2a'}
E     
E     Extra items in the left set:
E     'b13fec6b0333bd13d568ca78f8768598ee9ac009d27d61516933f98c1a73c19a'
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known
========================= 1 failed, 1 warning in 1.55s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]
========================= 1 passed, 1 warning in 1.65s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]
========================= 1 passed, 1 warning in 1.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]
========================= 1 passed, 1 warning in 1.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A done (its record's ``digest``); the same freeze's rerun puts B and fails its done record; then a third attempt for C fails its put: default holds B, named by the second's targets carried into the third's ``put_before``, beside A from the done record's ``digest``. Real path: M3's delta pass (scripts/workspaces/migrate_copy.py's plugins, design-tools and radar-exa steps) over moto's tables and secrets through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as a fix: red with the fix reverted (its own change, every hunk); its breaks written here.
- **Re-recorded** by voc-eval3/1: Moved at train 42's freeze (90e5b3a68): 7.542.00 (the mirror) rewrote the code around the Break; the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
