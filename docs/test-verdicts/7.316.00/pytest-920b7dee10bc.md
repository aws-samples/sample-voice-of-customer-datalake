---
item: 7.316.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_7_reads_the_lock_from_voc_aggregates
digest: e4ad95b74178afec397817cccff4587bf1996e7ef75cba31ac42ec064312955a
verdict: ACCEPT
evaluator: voc-eval/229
author: voc-mp-d/author
sha: 7b9add4b5
tree: e67ee2501c24e17224e6f4dd6911d43a613133f7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Precondition 7 of the migration into default: the migration lock, a lock of its own in voc-aggregates, taken by one holder at a time (a live lock refused and left as it was, the stale boundary still held, only its holder renewing or releasing); a deployment-scope erasure or retention window takes it for its run, waits and hands over while a migration step holds it (counted, failing named past its cap), renews its own locks meanwhile and frees it at its end; the dry run refuses while the lock is held, read from voc-aggregates.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_7_reads_the_lock_from_voc_aggregates
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7b9add4b5, the carry's HEAD.

## Break

In `migration_lock.py` line 91, one condition changed: `if row is None or row.get(_RELEASED_AT):` becomes `if not row is None or row.get(_RELEASED_AT):`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -88,7 +88,7 @@
     """The live holder (unreleased, taken within ``STALE_AFTER``), or None: one strongly consistent GetItem. A failed
     read raises (never read as free)."""
     row = consistent_item(table, MIGRATION_LOCK_KEY, ('pk', _HOLDER, _LOCKED_AT, _RELEASED_AT))
-    if row is None or row.get(_RELEASED_AT):
+    if not row is None or row.get(_RELEASED_AT):
         return None
     locked_at, holder_id = row.get(_LOCKED_AT), row.get(_HOLDER)
     if not isinstance(locked_at, str) or locked_at < (now - STALE_AFTER).isoformat():
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:658: in test_precondition_7_reads_the_lock_from_voc_aggregates
E   AssertionError: assert None == 'erasure-r1'
E    +  where None = <function readers_for.<locals>.<lambda> at 0xfb0590d8d850>()
E    +    where <function readers_for.<locals>.<lambda> at 0xfb0590d8d850> = Readers(s0_outcome=<function readers_for.<locals>.<lambda> at 0xfb0590b9ceb0>, s0_gap=<function readers_for.<locals>.<...aders_for.<locals>.<lambda> at 0xfb0590d8d900>, lock_holder=<function readers_for.<locals>.<lambda> at 0xfb0590d8d850>).lock_holder
E    +      where Readers(s0_outcome=<function readers_for.<locals>.<lambda> at 0xfb0590b9ceb0>, s0_gap=<function readers_for.<locals>.<...aders_for.<locals>.<lambda> at 0xfb0590d8d900>, lock_holder=<function readers_for.<locals>.<lambda> at 0xfb0590d8d850>) = _wired_readers(<module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'>, <shar
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_precondition_7_reads_the_lock_from_voc_aggregates
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Precondition 7 reads the lock from voc aggregates.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`, `migration_families.py`), the migration lock (`shared/migration_lock.py`) and the retention erasure (`jobs/retention`: its handler, runs and migration hold) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_lock.py` line 91, one condition changed: `if row is None or row.get(_RELEASED_AT):` becomes `if not row is None or row.get(_RELEASED_AT):`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 as 7.316.00 (at 7b9add4b5, tree e67ee250), the first record of this test: the Break, Red and Green above are this run's.
