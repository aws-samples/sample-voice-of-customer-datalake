---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
digest: 0e708a79b1a59584ec5b60923f61e267f8d035e0f2cd18c3c9bed5c89f8c22dd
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

M1 lists as stepped a prefix it does not place moves (scratch/, left to its ttl).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -457,7 +457,7 @@
 #: The prefixes an M2 step copies (migrate_copy.py's ``objects`` step, migration_objects.py ``COPY_PREFIXES``: the raw
 #: bucket's ``raw/`` and ``silver/``; a test on M2's side holds the two equal). Any other prefix placed ``moves``, the
 #: import bucket's included (named ``import:…``), refuses as a blocker's until its step lands with its name here.
-STEPPED_PREFIXES: Final = frozenset({'raw/', 'silver/'})
+STEPPED_PREFIXES: Final = frozenset({'raw/', 'silver/', 'scratch/'})
 
 
 def awaiting_step(name: str, kind: str) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_script.py:105: in test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
E   AssertionError: assert {'raw/', 'silver/'} == frozenset({'r...', 'silver/'})
E     
E     Extra items in the right set:
E     'scratch/'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes
========================= 1 failed, 1 warning in 0.48s =========================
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
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.51s =========================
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
