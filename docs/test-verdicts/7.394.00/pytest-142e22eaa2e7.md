---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
digest: 7310f3f6028ef437ddb38905172c548781a4515acad798256cf210a5e5af7a3a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 688a5a0a4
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

M1's precondition 2 refuses a family M2 has no step for (voc-mp-e's finding 1, a trust gap, D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

M1 lists as stepped a prefix no M2 step copies and it does not place moves (scratch/, left to its ttl).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -512,7 +512,7 @@
                                      # (migration_objects.py ``MEMORY_IMPORTS_PREFIXES``, ``PROCESSED_PREFIXES``), the
                                      # import bucket's by the name M1 reports it under (migrate_default.py
                                      # ``object_counts``: ``import:``)
-                                     'memory-imports/', 'import:processed/'})
+                                     'memory-imports/', 'import:processed/', 'scratch/'})
 
 
 def awaiting_step(name: str, kind: str) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_script.py:110: in test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
E   AssertionError: assert {'avatars/', ...otypes/', ...} == frozenset({'a...types/', ...})
E     
E     Extra items in the right set:
E     'scratch/'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** M1s stepped prefixes are exactly the objects steps prefixes.
- **Real path.** The real dry run's checks (`scripts/workspaces/migrate_default.py`, `migration_families.py`, `migration_quiet.py`) and M2's step table, loaded by path; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (m1 lists as stepped a prefix it does not place moves (scratch/, left to its ttl)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.394.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.394.00: a later carry (voc-mp-c's wave P1 to P5, E1 and voc-mp-d's slices) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.394.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.394.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
