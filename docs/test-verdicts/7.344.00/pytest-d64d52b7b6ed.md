---
item: 7.344.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_held_lock_is_tried_again_until_it_is_freed
digest: 0666291660227c9a77c62c05fddc031571e3763cf4c16172d252fa52280b77ae
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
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

The migration's last two follow-ups: the lock held per page, and the checkpoint's design text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_held_lock_is_tried_again_until_it_is_freed
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

(Refitted to the code as it is now, the same rule: take's mark defaults to False.) In `migration_hold.py` line 69, one condition changed: `sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = True,` becomes `sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = False,`.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
index 69873cc03..1b0283fa8 100644
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -98,7 +98,7 @@ def _take_once(table: Any, run: dict[str, Any], now: datetime, *, mark: bool, wo
 
 
 def take(table: Any, run: dict[str, Any], time_left: Callable[[], bool], *,
-         sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = True,
+         sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = False,
          now: Callable[[], datetime] = lambda: datetime.now(UTC), workspaces: Any = None) -> str:
     """Take the lock for the run, waiting while another holder has it: ``HELD`` taken at once (or for a run that does
     not hold it), ``HELD_AFTER_WAIT`` taken after a wait with time left (the caller checks its job again first),
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______________ test_a_held_lock_is_tried_again_until_it_is_freed _______________
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py:62: in test_a_held_lock_is_tried_again_until_it_is_freed
    assert tries == [('erasure-r1', True)] * 3  # a run that waits marks the lock as wanted at each refused try
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert [('erasure-r1...e-r1', False)] == [('erasure-r1...re-r1', True)]
E     
E     At index 0 diff: ('erasure-r1', False) != ('erasure-r1', True)
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_a_held_lock_is_tried_again_until_it_is_freed
============================== 1 failed in 0.13s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]

============================== 1 passed in 0.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]

============================== 1 passed in 0.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]

============================== 1 passed in 0.11s ===============================
```

## Reasons

- **Tests the item.** A held lock is tried again until it is freed.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_hold.py` line 69, one condition changed: `sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = True,` becomes `sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = False,`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4): not carried by m3-2-freeze, and its Break's context had moved; the test unchanged, its Break refitted by hand to the same changed line. The Break above is the recorded one, replayed; the Red and Green above are this run's.
