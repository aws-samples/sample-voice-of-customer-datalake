---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_a_prefix_that_moves_with_no_m2_step_yet_refuses_named[avatars/-False]
digest: 619d902eb07aa4329eeecfd8ee55c2427c3a0291f254d551727e0d9e9724f7fd
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-d/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M1's precondition 2 refuses a family M2 has no step for (voc-mp-e's finding 1, a trust gap, D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_a_prefix_that_moves_with_no_m2_step_yet_refuses_named[avatars/-False]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

The prefixes' verdict refuses blockers only again.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -591,7 +591,7 @@
     unplaced = [f'{name} ({entry.current + entry.noncurrent} versions)' for name, entry in sorted(counts.items())
                 if entry.kind == UNPLACED and entry.current + entry.noncurrent + entry.markers]
     blocked = [f'{name} ({entry.current + entry.noncurrent} versions)' for name, entry in sorted(counts.items())
-               if (entry.kind == BLOCKER or awaiting_step(name, entry.kind))
+               if (entry.kind == BLOCKER)
                and entry.current + entry.noncurrent + entry.markers]
     if not unplaced and not blocked:
         moving = sum(entry.current for entry in counts.values() if entry.kind == MOVES)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_quiet_script.py:664: in test_a_prefix_that_moves_with_no_m2_step_yet_refuses_named
E   assert (True, False) == (False, True)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_a_prefix_that_moves_with_no_m2_step_yet_refuses_named[avatars/-False]
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A prefix that moves with no m2 step yet refuses named.
- **Real path.** The real dry run's checks (`scripts/workspaces/migrate_default.py`, `migration_families.py`, `migration_quiet.py`) and M2's step table, loaded by path; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the prefixes' verdict refuses blockers only again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.394.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
