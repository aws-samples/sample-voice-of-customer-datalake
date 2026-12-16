---
item: 7.589.00
test: voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_the_bucket_copy_waits_for_the_erasures_reach_as_the_rows_do
digest: 8202af9e1e8d9afc313afe529a44109c6a4467b567d740c24f8adc5f1f7bc512
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering bucket's erasure, part B (the owner's "Build it first"; the Mac's answer Q3 of 2026-12-13: an issue's text and its authors' logins are reached through an erased review id; TENETS.md D…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_the_bucket_copy_waits_for_the_erasures_reach_as_the_rows_do
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

E2's hold on the engineering objects' copy is back: migrate_copy.py names ENGINEERING_OBJECTS_HELD again, as before the bucket's erasure was built.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2763,6 +2763,7 @@
 #: carries -c migrationDefault naming default's id (lib/utils/migration-default.ts), since until then an erasure by
 #: email walks only the originals and would miss the copies. Deploy with the flag, then run the step again.
 ERASURE_NOT_READY: Final = 'erasure_not_ready'
+ENGINEERING_OBJECTS_HELD: Final = True  # voc-eval break
 ERASURE_GATED_STEPS: Final = frozenset({'engineering', 'engineering-agents'})
 #: voc-retention's variables that name the id its erasure walks besides ``default`` (LOCKSTEP with
 #: lib/utils/migration-default.ts ``MIGRATION_DEFAULT_ENV`` and lambda/shared/engineering_scope.py's variable) and its
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py:77: in test_the_bucket_copy_waits_for_the_erasures_reach_as_the_rows_do
E   AssertionError: assert not True
E    +  where True = hasattr(<module 'migrate_copy' from 'voc-datalake/scripts/workspaces/migrate_copy.py'>, 'ENGINEERING_OBJECTS_HELD')
FAILED voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_the_bucket_copy_waits_for_the_erasures_reach_as_the_rows_do
========================= 1 failed, 1 warning in 0.97s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The bucket copy waits for the erasures reach as the rows do.
- **Real path.** The real M2 script's module (scripts/workspaces/migrate_copy.py) as the operator loads it; nothing is stood in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (e2's hold on the engineering objects' copy is back: migrate_copy.py names ENGINEERING_OBJECTS_HELD again, as before the bucket's erasure was built), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Its break drafted here at the records (the test was registered after the pre-judges): the hold 7.589.00 lifted, back.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
