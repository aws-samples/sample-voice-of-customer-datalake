---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_resumed_freeze_is_marked_under_its_own_holder
digest: 9e7221201fec218df65871327208cc6e0bdc61c253e1764316fb4d93c2881d22
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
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
@@ -717,7 +717,7 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:189: in test_a_resumed_freeze_is_marked_under_its_own_holder
E   AssertionError: assert ('write_mark', 'migration-m3-earlier') in [('take', 'migration-m3-run123'), ('sleep', 90), ('renew', 'migration-m3-run123'), ('renew', 'migration-m3-run123'), (...on-m3-run123'), ('opening', 'migration-m3-run123', True, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'migration-m3-earlier'), ...]
E    +  where [('take', 'migration-m3-run123'), ('sleep', 90), ('renew', 'migration-m3-run123'), ('renew', 'migration-m3-run123'), (...on-m3-run123'), ('opening', 'migration-m3-run123', True, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'migration-m3-earlier'), ...] = <shared.test.test_migrate_cutover_mark.MarkingStore object at 0xf164f6ccfb60>.calls
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_resumed_freeze_is_marked_under_its_own_holder
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_resumed_freeze_is_marked_under_its_own_holder`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.476.00, for its own evaluator, voc-eval3: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_mark.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
