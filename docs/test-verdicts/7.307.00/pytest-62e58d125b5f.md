---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_members_detail_never_names_a_sub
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_members_detail_never_names_a_sub
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

The members' detail names the accounts in neither group (their subs, not a count).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_people.py b/voc-datalake/scripts/workspaces/migration_people.py
--- a/voc-datalake/scripts/workspaces/migration_people.py
+++ b/voc-datalake/scripts/workspaces/migration_people.py
@@ -91,7 +91,7 @@
             'disabled': sum(1 for sub in roles if people.accounts.get(sub) is not True),
             'enabled_admin': sum(1 for sub, role in roles.items()
                                  if role == ROLE_ADMIN and people.accounts.get(sub) is True),
-            'neither_group': len(others),
+            'neither_group': others,
             'neither_group_owning_rows': sum(1 for sub in others if owning.get(sub) is not False)}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_people_script.py:120: in test_the_members_detail_never_names_a_sub
E   assert 'sub-' not in '1 admins an...t choice yet'
E     
E     'sub-' is contained here:
E       abled), ['sub-out-2'] accounts in neither group (1 owning deployment rows); no enabled account would be default's admin; 1 accounts in neither group own deployment rows (conversations, memories or objectives): M2 refuses until the operator resolves each, invited or left out (the design's "The members"), and nothing records that choice yet
E     ?           ++++
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_members_detail_never_names_a_sub
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `migration_people.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The members detail never names a sub.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the members' detail names the accounts in neither group (their subs, not a count)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
