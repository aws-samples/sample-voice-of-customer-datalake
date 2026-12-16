---
item: 7.418.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key
digest: 39ade98280a14955a4ca1dc8d4e59464f4c40b09d40d8080c47710420fbdd523
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The voc-projects wave: M2's company-personas step copies the deployment's company persona library into default, with each persona's avatar.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

A copied persona's `avatar_url` keeps naming the deployment's avatar.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -259,7 +259,7 @@
     avatar = item.get(AVATAR_ATTRIBUTE)
     if isinstance(avatar, str) and avatar.startswith(S3_URI_PREFIX):
         bucket, _, key = avatar[len(S3_URI_PREFIX):].partition('/')
-        changed[AVATAR_ATTRIBUTE] = f'{S3_URI_PREFIX}{bucket}/{_ws_key(ws, avatar_target(key))}'
+        changed[AVATAR_ATTRIBUTE] = avatar
     for name in DOCUMENT_KEY_ATTRIBUTES:
         key = item.get(name)
         if isinstance(key, str) and key:
```

## Red

```
____ test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py:250: in test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key
    assert persona['avatar_url'] == f's3://{RAW_BUCKET}/ws/{deployment.ws}/avatars/per_b/per_b.png'
E   AssertionError: assert 's3://voc-raw...ars/per_b.png' == 's3://voc-raw...r_b/per_b.png'
E     
E     - s3://voc-raw-data-test/ws/ws_01M9ZBJH4H0DJ5KSHAEKJ9C298/avatars/per_b/per_b.png
E     + s3://voc-raw-data-test/avatars/per_b.png
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

```
============================== 1 passed in 1.35s ===============================
```

## Reasons

- **Tests the item.** A missing avatar is counted and its row still names the copys key.
- **Real path.** The real operator step (`migrate_copy.py`'s company_personas step, `migration_library.py`, the row-object path) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a copied persona's `avatar_url` keeps naming the deployment's avatar), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.418.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.418.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
