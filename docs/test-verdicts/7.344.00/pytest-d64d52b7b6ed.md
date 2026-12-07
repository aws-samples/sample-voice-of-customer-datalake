---
item: 7.344.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_held_lock_is_tried_again_until_it_is_freed
digest: cad43e627e1bf8f1d5cc5b1ba475442f8c45ffdd2bdfa5622b452e996f64c8d4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's last two follow-ups: the lock held per page, and the checkpoint's design text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_held_lock_is_tried_again_until_it_is_freed
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migration_hold.py` line 69, one condition changed: `sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = True,` becomes `sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = False,`.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -66,7 +66,7 @@
 
 
 def take(table: Any, run: dict[str, Any], time_left: Callable[[], bool], *,
-         sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = True,
+         sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = False,
          now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> str:
     """Take the lock for the run, waiting while another holder has it: ``HELD`` taken at once (or for a run that does
     not hold it), ``HELD_AFTER_WAIT`` taken after a wait with time left (the caller checks its job again first),
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py F         [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py:62: in test_a_held_lock_is_tried_again_until_it_is_freed
E   AssertionError: assert [('erasure-r1...e-r1', False)] == [('erasure-r1...re-r1', True)]
E     
E     At index 0 diff: ('erasure-r1', False) != ('erasure-r1', True)
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_held_lock_is_tried_again_until_it_is_freed
========================= 1 failed, 1 warning in 0.15s =========================
```

## Green

After `migration_hold.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.12s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.12s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.11s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A held lock is tried again until it is freed.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_hold.py` line 69, one condition changed: `sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = True,` becomes `sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = False,`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
