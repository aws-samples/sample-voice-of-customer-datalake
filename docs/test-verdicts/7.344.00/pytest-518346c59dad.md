---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migration_lock.py::test_a_mark_that_fails_leaves_the_refusal_standing
digest: ed25d6b432cbab3e72f53ebbe1cda6fb0a945a77cc44358f16dcfa7b3dedb826
verdict: ACCEPT
evaluator: voc-eval/233
author: voc-mp-d/author
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_lock.py::test_a_mark_that_fails_leaves_the_refusal_standing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migration_lock.py` line 66, one condition changed: `def take(table: Any, holder_id: str, now: datetime, *, mark: bool = True) -> None:` becomes `def take(table: Any, holder_id: str, now: datetime, *, mark: bool = False) -> None:`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -63,7 +63,7 @@
     only past its cap of waits: jobs/retention/migration_hold.py)."""
 
 
-def take(table: Any, holder_id: str, now: datetime, *, mark: bool = True) -> None:
+def take(table: Any, holder_id: str, now: datetime, *, mark: bool = False) -> None:
     """Take the lock for ``holder_id`` while it is free or already ``holder_id``'s (a conditional update, so two takers
     never both win; another taker's mark left on the row); ``MigrationLockHeld`` when another holder has it, the row
     first marked as wanted by ``holder_id`` (``_mark_wanted``) unless ``mark`` is False (a taker that will not try
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py F                 [100%]
voc-datalake/lambda/shared/test/test_migration_lock.py:268: in test_a_mark_that_fails_leaves_the_refusal_standing
E   AssertionError: assert {'Key': {'pk'...job_id'}, ...} == {'Key': {'pk'...job_id'}, ...}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'ExpressionAttributeValues': {':stale': '2026-12-05T11:00:00+00:00', ':me': 'erasure-run-1', ':now': '2026-12-05T12:00:00+00:00'}} != {'ExpressionAttributeValues': {':me': 'erasure-run-1', ':now': '2026-12-05T12:00:00+00:00'}}
E     {'ExpressionAttributeNames': {'#released': 'released_at', '#locked': 'locked_at', '#holder': 'job_id'}} != {'ExpressionAttributeNames': {'#wanted_by': 'wanted_by', '#wanted_at': 'wanted_at', '#holder': 'job_id'}}
E     {'ConditionExpression': 'attribute_not_exists(pk) OR attribute_exists(#release...
E     
FAILED voc-datalake/lambda/shared/test/test_migration_lock.py::test_a_mark_that_fails_leaves_the_refusal_standing
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A mark that fails leaves the refusal standing.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_lock.py` line 66, one condition changed: `def take(table: Any, holder_id: str, now: datetime, *, mark: bool = True) -> None:` becomes `def take(table: Any, holder_id: str, now: datetime, *, mark: bool = False) -> None:`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
