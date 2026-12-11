---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_pool_read_in_exactly_its_cap_is_whole_and_one_page_more_refuses
digest: 70db2830ddea88c5e6fe06543b9a1b3a73a71a55a50e87017cf0f534566a3d48
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

Slice 3h-M1b-3, M1's last part: the dry run reads the people (default's members to be from the pool's admins and users, refusing with no enabled admin or an account in neither group owning rows), the tokens and grants, the review links and forms (refusing on an enabled form the public routes cannot route), the webhook senders and the freeze's estimate, each reading not made refusing, and the report and output naming counts and ids only, never a sub.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_pool_read_in_exactly_its_cap_is_whole_and_one_page_more_refuses
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migration_people.py` line 138, `!=` made `==`: `if attribute.get('Name') == 'sub' and attribute.get('Value')), None)` becomes `if attribute.get('Name') != 'sub' and attribute.get('Value')), None)`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_people.py b/voc-datalake/scripts/workspaces/migration_people.py
--- a/voc-datalake/scripts/workspaces/migration_people.py
+++ b/voc-datalake/scripts/workspaces/migration_people.py
@@ -135,7 +135,7 @@
 
 def _sub(user: Mapping[str, Any]) -> str:
     sub = next((str(attribute.get('Value')) for attribute in user.get('Attributes', [])
-                if attribute.get('Name') == 'sub' and attribute.get('Value')), None)
+                if attribute.get('Name') != 'sub' and attribute.get('Value')), None)
     if sub is None:
         raise NotRead('an account with no sub attribute')
     return sub
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_pool_read_in_exactly_its_cap_is_whole_and_one_page_more_refuses ____
voc-datalake/lambda/shared/test/test_migration_people_script.py:214: in test_a_pool_read_in_exactly_its_cap_is_whole_and_one_page_more_refuses
    assert set(people.pool_people(cognito, 'p', 2).accounts) == {'a', 'u'}
E   AssertionError: assert {'someone@example.com'} == {'a', 'u'}
E     
E     Extra items in the left set:
E     'someone@example.com'
E     Extra items in the right set:
E     'a'
E     'u'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_pool_read_in_exactly_its_cap_is_whole_and_one_page_more_refuses
============================== 1 failed in 0.39s ===============================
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

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.35s ===============================
```

## Reasons

- **Tests the item.** A pool read in exactly its cap is whole and one page more refuses.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_people.py` line 138, `!=` made `==`: `if attribute.get('Name') == 'sub' and attribute.get('Value')), None)` becomes `if attribute.get('Name') != 'sub' and attribute.get('Value')), None)`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (the landing fixes moved this test's digest: it now pins 7.352.00's routable pattern, which also routes a pf_ pin form id): the recorded break remade by hand on today's line, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
