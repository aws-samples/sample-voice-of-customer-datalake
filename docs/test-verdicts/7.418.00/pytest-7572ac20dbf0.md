---
item: 7.418.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_an_avatar_the_copy_cannot_follow_refuses_before_any_write[another-bucket]
digest: ce9730650fff0fdea0b89ff295144b748cf1a5f87116ce1bd7cd3bddde7fb305
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The voc-projects wave: M2's company-personas step copies the deployment's company persona library into default, with each persona's avatar.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_an_avatar_the_copy_cannot_follow_refuses_before_any_write[another-bucket]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

An avatar the copy cannot follow stops the step under another reason than `object_elsewhere`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -80,7 +80,7 @@
 PROTOTYPE_FORMAT: Final = 'prototype_format'
 HTML_FORMAT: Final = 'html'
 S3_URI_PREFIX: Final = 's3://'
-OBJECT_ELSEWHERE: Final = 'object_elsewhere'
+OBJECT_ELSEWHERE: Final = 'object_misplaced'
 #: The characters no plain key holds (shared/avatar.py ``_NOT_IN_A_KEY``).
 NOT_IN_A_KEY: Final = frozenset('%\\?')
 COPIED: Final = engine.COPIED
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py:213: in test_an_avatar_the_copy_cannot_follow_refuses_before_any_write
E   AssertionError: assert ('refused', '...any_personas') == ('refused', '...any_personas')
E     
E     At index 1 diff: 'object_misplaced' != 'object_elsewhere'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_an_avatar_the_copy_cannot_follow_refuses_before_any_write[another-bucket]
========================= 1 failed, 1 warning in 1.82s =========================
```

## Green

After `migration_row_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py .  [100%]
========================= 1 passed, 1 warning in 1.18s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py .  [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py .  [100%]
========================= 1 passed, 1 warning in 1.72s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An avatar the copy cannot follow refuses before any write.
- **Real path.** The real operator step (`migrate_copy.py`'s company_personas step, `migration_library.py`, the row-object path) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (an avatar the copy cannot follow stops the step under another reason than `object_elsewhere`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.418.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
