---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_an_erasure_that_starts_waiting_mid_pass_waits_for_its_end
digest: 5278f9359f5f4ce23ae7ef330c70b92d7cb72f83f5c23836c7ea28eebe01e4ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_an_erasure_that_starts_waiting_mid_pass_waits_for_its_end
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migrate_copy.py` line 170, one condition changed: `renew_lock: Callable[[str], bool] = lambda _holder: True` becomes `renew_lock: Callable[[str], bool] = lambda _holder: False`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -167,7 +167,7 @@
     #: Renew the lock's ``locked_at`` while the holder still has it (shared/migration_lock.py ``renew``): the member
     #: pass's one hold, every ``RENEW_EVERY`` adds, so a long pass never lets its lock go stale; False when the hold
     #: was lost, and the pass stops there (``migration_lock``).
-    renew_lock: Callable[[str], bool] = lambda _holder: True
+    renew_lock: Callable[[str], bool] = lambda _holder: False
     put_checkpoint: Callable[[Mapping[str, Any], Sequence[Mapping[str, Any]]], None] = lambda _row, _records: None
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_members.py:224: in test_an_erasure_that_starts_waiting_mid_pass_waits_for_its_end
E   AssertionError: assert ('refused', None, 1) == ('ready', 'members_added', 1)
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_members.py::test_an_erasure_that_starts_waiting_mid_pass_waits_for_its_end
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_members.py .           [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An erasure that starts waiting mid pass waits for its end.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 170, one condition changed: `renew_lock: Callable[[str], bool] = lambda _holder: True` becomes `renew_lock: Callable[[str], bool] = lambda _holder: False`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
