---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
digest: 09814a6ef88f2233da05d18c8083f22cab73485698f137ddd415fab2fae6eb94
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
@@ -466,7 +466,7 @@
 #: the cleanup too); a test on M2's side holds the
 #: lists equal. Any other prefix placed ``moves``, the import bucket's included (named ``import:…``), refuses as a
 #: blocker's until its step lands with its name here.
-STEPPED_PREFIXES: Final = frozenset({'raw/', 'silver/', 'avatars/', 'projects/', 'prototypes/', 'library/'})
+STEPPED_PREFIXES: Final = frozenset({'raw/', 'silver/', 'avatars/', 'projects/', 'prototypes/', 'library/', 'scratch/'})
 
 
 def awaiting_step(name: str, kind: str) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_script.py:107: in test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
E   AssertionError: assert {'avatars/', .../', 'silver/'} == frozenset({'a...ratch/', ...})
E     
E     Extra items in the right set:
E     'scratch/'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.44s =========================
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
