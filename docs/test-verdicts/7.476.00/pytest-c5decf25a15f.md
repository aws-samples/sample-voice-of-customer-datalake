---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
digest: 7f92717ba49b2fe2806d9f71b8130424689196c02977ae96f360f25abc25e00a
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

The test file run on this break; its section, red at its own assertion:

```
__________ test_every_entry_of_the_transaction_has_its_named_refusal ___________
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:78: in test_every_entry_of_the_transaction_has_its_named_refusal
    assert writer.REASONS == ('marked', 'freeze_foreign', 'lock_lost', 'default_not_migrating')
E   AssertionError: assert ('marked', 'l...ot_migrating') == ('marked', 'f...ot_migrating')
E     
E     At index 1 diff: 'lock_lost' != 'freeze_foreign'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
========================= 4 failed, 6 passed in 1.20s ==========================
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

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.60s ===============================
```

## Reasons

`test_every_entry_of_the_transaction_has_its_named_refusal`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
