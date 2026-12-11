---
item: 7.418.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key
digest: 78a0520bc4f77be37979aec3cee751afb266481cfe0cf80e5da2bf1dd5411256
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py:250: in test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key
E   AssertionError: assert 's3://voc-raw...ars/per_b.png' == 's3://voc-raw...r_b/per_b.png'
E     
E     - s3://voc-raw-data-test/ws/ws_01M9JFJY4P3MH7ZJ6AZ5XHDZXD/avatars/per_b/per_b.png
E     + s3://voc-raw-data-test/avatars/per_b.png
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `migration_row_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py .  [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py .  [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py .  [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
