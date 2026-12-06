---
item: 7.368.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status]
digest: fc1dd3881c24c33f290dfc23611d14b5199d68b1d39fda62e0ef3260c34736f2
verdict: ACCEPT
evaluator: voc-eval/238
author: voc-mp-j/author
sha: f926448db
tree: 72706d64348afb92514d4d21b027380eda0b4823
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the memory (#3 of the M2 split).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 9's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f926448db.

## Break

A company memory in an unknown status partition is copied.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -822,7 +822,7 @@
         raise copier.ItemRefused('memory', UNKNOWN_STATUS_INDEX)
     if is_memory and source != COMPANY_MEMORY_PK and not source.startswith(PERSONAL_MEMORY_PREFIX):
         raise copier.ItemRefused('memory', UNLISTED_PARTITION)
-    if source == COMPANY_MEMORY_PK and tail is not None and tail not in COMPANY_STATUS_INDEXES:
+    if False:
         raise copier.ItemRefused('memory', UNKNOWN_STATUS_INDEX)
     if source.startswith(PERSONAL_MEMORY_PREFIX) and tail not in PERSONAL_STATUS_INDEXES:
         raise copier.ItemRefused('memory', UNLISTED_PARTITION)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:124: in test_a_memory_naming_another_index_refuses_the_step
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:67: in _assert_refused
E   AssertionError: assert ('ready', None, None) == ('refused', '...ex', 'memory')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_a_memory_naming_another_index_refuses_the_step[True-an-unknown-status]
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py .            [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py .            [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_memory.py .            [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A memory naming another index refuses the step.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine migration_copy.py and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, counts and refusal codes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a company memory in an unknown status partition is copied), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/238 on voc-lead's train 9 as 7.368.00 (at f926448db, tree 72706d64), the first record of this test at its landing number: the Break, Red and Green above are this run's.
