---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_m1b3s_readers_each_read_their_own_table
digest: 384298d042b92596ea0cce417e4ce7b9c0b01136a73869dcb11a65aaeddb32b9
verdict: ACCEPT
evaluator: voc-eval/226
author: voc-mp-d/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-3, M1's last part: the dry run reads the people (default's members to be from the pool's admins and users, refusing with no enabled admin or an account in neither group owning rows), the tokens and grants, the review links and forms (refusing on an enabled form the public routes cannot route), the webhook senders and the freeze's estimate, each reading not made refusing, and the report and output naming counts and ids only, never a sub.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_m1b3s_readers_each_read_their_own_table
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migrate_default.py` line 779, one condition changed: `pool=lambda pages: None if pool is None else people.pool_people(aws.client('cognito-idp'),` becomes `pool=lambda pages: None if not pool is None else people.pool_people(aws.client('cognito-id`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -776,7 +776,7 @@
         work=work,
         schedules=lambda pages: quiet.stack_schedules(aws.client('events'), aws.client('scheduler'), resources, pages),
         prefixes=lambda pages: object_counts(aws.client('s3'), buckets, pages),
-        pool=lambda pages: None if pool is None else people.pool_people(aws.client('cognito-idp'), pool, pages),
+        pool=lambda pages: None if not pool is None else people.pool_people(aws.client('cognito-idp'), pool, pages),
         owns_rows=lambda sub: people.owns_rows(conversations, aggregates, memory, sub),
         project_people=lambda pages: people.project_people(dynamodb, projects, pages),
         tokens=lambda pages: people.token_rows(projects, pages),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:961: in test_m1b3s_readers_each_read_their_own_table
E   assert None is not None
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_m1b3s_readers_each_read_their_own_table
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** M1b3s readers each read their own table.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_default.py` line 779, one condition changed: `pool=lambda pages: None if pool is None else people.pool_people(aws.client('cognito-idp'),` becomes `pool=lambda pages: None if not pool is None else people.pool_people(aws.client('cognito-id`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
