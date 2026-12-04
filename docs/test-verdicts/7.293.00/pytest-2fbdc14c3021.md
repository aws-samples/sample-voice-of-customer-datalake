---
item: 7.293.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_report_is_its_operators_alone
digest: 39aaf1c5a49fe0228184d9c78bf167983664ceff1f38f1b110ca49d31c296429
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0d60b9682
tree: a37d6d195ad83e37ce2a2de6e2b0e2a10a672f05
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-1 of the migration into default: the dry run sorts every row of the deployment's scope into the family the migration treats it as (by its partition key and, where the design splits a partition, its sort key; a workspace's row, by its key or its form's owner attribute, never counted), counts each family and its rows that may hold a person's data, refuses a row no form claims (named by its form, never its key) and any row of a family with no workspace form yet (precondition 2), reads each table by key only within its page cap (never a partial count), and writes its report readable by its operator alone.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_report_is_its_operators_alone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3682cac03, the carry's base.

## Break

An existing report file keeps its mode (only a new one is made 0600).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -548,7 +548,6 @@
     """The report, readable by its operator alone (0600: an operator's record, not for the machine's other users)."""
     target.parent.mkdir(parents=True, exist_ok=True)
     target.touch(mode=0o600, exist_ok=True)
-    target.chmod(0o600)
     target.write_text(json.dumps(report, indent=2) + '\n', 'utf-8')
     return target
 
```

## Red

```
____________________ test_the_report_is_its_operators_alone ____________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:850: in test_the_report_is_its_operators_alone
    assert script._write({'status': 'refused'}, existing).stat().st_mode & 0o777 == 0o600
E   AssertionError: assert (33188 & 511) == 384
E    +  where 33188 = os.stat_result(st_mode=33188, st_ino=11044886, st_dev=66305, st_nlink=1, st_uid=1001, st_gid=1001, st_size=26, st_atime=1796423692, st_mtime=1796423692, st_ctime=1796423692).st_mode
E    +    where os.stat_result(st_mode=33188, st_ino=11044886, st_dev=66305, st_nlink=1, st_uid=1001, st_gid=1001, st_size=26, st_atime=1796423692, st_mtime=1796423692, st_ctime=1796423692) = stat()
E    +      where stat = PosixPath('<tmp>').stat
E    +        where PosixPath('<tmp>') = <function _write at 0xfffdf1ea21f0>({'status': 'refused'}, PosixPath('<tmp>'))
E    +          where <function _write at 0xfffdf1ea21f0> = <module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'>._write
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_report_is_its_operators_alone
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_report_is_its_operators_alone
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.37s ===============================
```

## Reasons

- **Tests the item.** The report is its operators alone.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its families (`migration_families.py`): their classifier, counts and checks called directly, the table reader over moto or a paged stub, and the report writer on a temporary folder; nothing of the rule under test mocked.
- **Not a tautology.** The expected families, kinds, checks and modes are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (an existing report file keeps its mode (only a new one is made 0600)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/219 on voc-lead's carry of voc-mp-d's 3h-M1b-1 as 7.293.00 (tree 58847d32, at 3682cac03), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a37d6d19 at 0d60b9682 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
