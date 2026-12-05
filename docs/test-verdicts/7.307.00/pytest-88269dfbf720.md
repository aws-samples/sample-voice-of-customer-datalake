---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_m1b3s_readers_each_read_their_own_table
digest: 4409a86e4b35264f0744657f7dc1a6a07f9f6f379bed09a27d722864e9b738be
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: f55325f6b
tree: dae0178fbcc7b4c3f49eac9b22cf5d94697199da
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
_________________ test_m1b3s_readers_each_read_their_own_table _________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:961: in test_m1b3s_readers_each_read_their_own_table
    assert found is not None
E   assert None is not None
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_m1b3s_readers_each_read_their_own_table
============================== 1 failed in 0.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_m1b3s_readers_each_read_their_own_table
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

## Reasons

- **Tests the item.** M1b3s readers each read their own table.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_default.py` line 779, one condition changed: `pool=lambda pages: None if pool is None else people.pool_people(aws.client('cognito-idp'),` becomes `pool=lambda pages: None if not pool is None else people.pool_people(aws.client('cognito-id`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
