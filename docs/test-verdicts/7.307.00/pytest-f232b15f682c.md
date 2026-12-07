---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_forms_are_read_from_their_partition_and_enabled_as_the_public_route_reads_it
digest: a5b198575370f4fc4e924b2370d7fafa25418f79e69f10a3f909629d856dfb77
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: c9289346d9d6e61e46ddd0580a557df6bbd5b94e
tree: 167d148a743959e2ffe9a4daa35fe410c3005c12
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_forms_are_read_from_their_partition_and_enabled_as_the_public_route_reads_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migration_people.py` line 291, one condition changed: `return [(str(item['sk']).removeprefix(FORM_SK_PREFIX), bool(item.get('enabled', False))) f` becomes `return [(str(item['sk']).removeprefix(FORM_SK_PREFIX), bool(item.get('enabled', True))) fo`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_people.py b/voc-datalake/scripts/workspaces/migration_people.py
--- a/voc-datalake/scripts/workspaces/migration_people.py
+++ b/voc-datalake/scripts/workspaces/migration_people.py
@@ -288,7 +288,7 @@
         'KeyConditionExpression': '#p = :p AND begins_with(#k, :form)', 'ProjectionExpression': '#k, #e',
         'ExpressionAttributeNames': {'#p': 'pk', '#k': 'sk', '#e': 'enabled'},
         'ExpressionAttributeValues': {':p': FORMS_PK, ':form': FORM_SK_PREFIX}}, max_pages, 'the forms')
-    return [(str(item['sk']).removeprefix(FORM_SK_PREFIX), bool(item.get('enabled', False))) for item in items]
+    return [(str(item['sk']).removeprefix(FORM_SK_PREFIX), bool(item.get('enabled', True))) for item in items]
 
 
 def forms_verdict(links: int, forms: Iterable[tuple[str, bool]]) -> tuple[bool, str, dict[str, Any]]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_the_forms_are_read_from_their_partition_and_enabled_as_the_public_route_reads_it _
voc-datalake/lambda/shared/test/test_migration_people_script.py:590: in test_the_forms_are_read_from_their_partition_and_enabled_as_the_public_route_reads_it
    assert sorted(people.form_rows(aggregates, 5)) == [('fd_1', True), ('fd_2', False), ('fd_3', True),
E   AssertionError: assert [('fd_1', Tru..., False), ...] == [('fd_1', Tru..., False), ...]
E     
E     At index 3 diff: ('fd_4', True) != ('fd_4', False)
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_forms_are_read_from_their_partition_and_enabled_as_the_public_route_reads_it
============================== 1 failed in 0.58s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.54s ===============================
```

## Reasons

- **Tests the item.** The forms are read from their partition and enabled as the public route reads it.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_people.py` line 291, one condition changed: `return [(str(item['sk']).removeprefix(FORM_SK_PREFIX), bool(item.get('enabled', False))) f` becomes `return [(str(item['sk']).removeprefix(FORM_SK_PREFIX), bool(item.get('enabled', True))) fo`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
