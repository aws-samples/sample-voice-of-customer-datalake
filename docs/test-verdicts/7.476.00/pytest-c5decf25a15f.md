---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
digest: 74230a377f0def05073218733d2492b36467ff7ccbbd0b8c61859c852344bc1b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
```

## Break

In `voc-datalake/scripts/workspaces/migrate_mark.py`, `REASONS: Final = (MARKED, FREEZE_FOREIGN, LOCK_LOST, DEFAULT_NOT_MIGRATING)` became `REASONS: Final = (MARKED, LOCK_LOST, FREEZE_FOREIGN, DEFAULT_NOT_MIGRATING)  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -46,7 +46,7 @@
 LOCK_LOST: Final = 'lock_lost'
 DEFAULT_NOT_MIGRATING: Final = 'default_not_migrating'
 #: The transaction's entries' refusals, in its entries' order (``mark_items``).
-REASONS: Final = (MARKED, FREEZE_FOREIGN, LOCK_LOST, DEFAULT_NOT_MIGRATING)
+REASONS: Final = (MARKED, LOCK_LOST, FREEZE_FOREIGN, DEFAULT_NOT_MIGRATING)  # voc-eval3 break
 #: A transaction cancelled for another cause than a condition (contention, throttling): nothing was written, so the
 #: run refuses by this name and lifts the freeze (round 2's S2-2), never keeps it as if a mark might have landed.
 MARK_CANCELLED: Final = 'mark_cancelled'
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:78: in test_every_entry_of_the_transaction_has_its_named_refusal
E   AssertionError: assert ('marked', 'l...ot_migrating') == ('marked', 'f...ot_migrating')
E     
E     At index 1 diff: 'lock_lost' != 'freeze_foreign'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
========================= 1 failed, 1 warning in 0.62s =========================
```

## Green

After `migrate_mark.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

## Reasons

`test_every_entry_of_the_transaction_has_its_named_refusal`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
