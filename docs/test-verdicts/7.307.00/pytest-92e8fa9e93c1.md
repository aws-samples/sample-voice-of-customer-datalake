---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_tokens_are_read_from_their_partition_never_their_hash_or_name
digest: f7cc98833fcaf5053423153132a1ef1a16280fe2ca6250cf91ea5646a5188fec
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_tokens_are_read_from_their_partition_never_their_hash_or_name
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migration_people.py` line 219, one condition changed: `for hashed, test in ((True, 'attribute_exists(#h)'), (False, 'attribute_not_exists(#h)'))` becomes `for hashed, test in ((False, 'attribute_exists(#h)'), (False, 'attribute_not_exists(#h)'))`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_people.py b/voc-datalake/scripts/workspaces/migration_people.py
--- a/voc-datalake/scripts/workspaces/migration_people.py
+++ b/voc-datalake/scripts/workspaces/migration_people.py
@@ -216,7 +216,7 @@
     which shared/mcp_oauth_grants.py ``is_grant`` reads)."""
     aliases = {f'#a{index}': name for index, name in enumerate(TOKEN_ATTRIBUTES)}
     return [{**item, 'secret_hash': hashed}
-            for hashed, test in ((True, 'attribute_exists(#h)'), (False, 'attribute_not_exists(#h)'))
+            for hashed, test in ((False, 'attribute_exists(#h)'), (False, 'attribute_not_exists(#h)'))
             for item in quiet.query_items(projects, {
                 'KeyConditionExpression': '#p = :p AND begins_with(#k, :token)', 'FilterExpression': test,
                 'ProjectionExpression': ', '.join(aliases),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_people_script.py:433: in test_the_tokens_are_read_from_their_partition_never_their_hash_or_name
E   AssertionError: assert [{'created_by..._grant', ...}] == [{'created_by...K9J0H1', ...}]
E     
E     At index 0 diff: {'created_by': 'a', 'project_id': 'p1', 'expires_at': '2026-12-14T12:00:00+00:00', 'secret_hash': False} != {'created_by': 'a', 'expires_at': '2026-12-14T12:00:00+00:00', 'project_id': 'p1', 'secret_hash': True}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_tokens_are_read_from_their_partition_never_their_hash_or_name
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migration_people.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The tokens are read from their partition never their hash or name.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_people.py` line 219, one condition changed: `for hashed, test in ((True, 'attribute_exists(#h)'), (False, 'attribute_not_exists(#h)'))` becomes `for hashed, test in ((False, 'attribute_exists(#h)'), (False, 'attribute_not_exists(#h)'))`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
