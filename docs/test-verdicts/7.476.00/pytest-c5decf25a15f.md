---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
digest: 82c888550a8fa2ab7125f2a1953f0ff819d2b91d0b4f3d1365cc240d9dced787
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

The recorded break replayed on this tree; the test red at its own assertion:

```
__________ test_every_entry_of_the_transaction_has_its_named_refusal ___________
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:78: in test_every_entry_of_the_transaction_has_its_named_refusal
    assert writer.REASONS == ('marked', 'freeze_foreign', 'lock_lost', 'default_not_migrating')
E   AssertionError: assert ('marked', 'l...ot_migrating') == ('marked', 'f...ot_migrating')
E     
E     At index 1 diff: 'lock_lost' != 'freeze_foreign'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,479+0000","service":"test-shared","workspace_id":"ws_01M9JFJXYVEQBQBYPPD4Z20TV8"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_every_entry_of_the_transaction_has_its_named_refusal
============================== 1 failed in 0.58s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.56s ===============================
```

## Reasons

`test_every_entry_of_the_transaction_has_its_named_refusal`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
