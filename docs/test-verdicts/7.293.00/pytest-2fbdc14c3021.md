---
item: 7.293.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_report_is_its_operators_alone
digest: 5bd08622de4b0215e9c2c3c6adfc1f21ebd00c983a2c81b3734b72a6325b14f6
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

Slice 3h-M1b-1 of the migration into default: the dry run sorts every row of the deployment's scope into the family the migration treats it as (by its partition key and, where the design splits a partition, its sort key; a workspace's row, by its key or its form's owner attribute, never counted), counts each family and its rows that may hold a person's data, refuses a row no form claims (named by its form, never its key) and any row of a family with no workspace form yet (precondition 2), reads each table by key only within its page cap (never a partial count), and writes its report readable by its operator alone.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_report_is_its_operators_alone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3682cac03, the carry's base.

## Break

The report is written readable by others (0644, not 0600).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -1223,7 +1223,7 @@
     folder.mkdir(mode=0o700, parents=True, exist_ok=True)
     if folder.resolve() == reports_dir.resolve():
         folder.chmod(0o700)
-    handle = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
+    handle = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
     with os.fdopen(handle, 'w', encoding='utf-8') as out:
         out.write(json.dumps(report, indent=2) + '\n')
     return target
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________________ test_the_report_is_its_operators_alone ____________________
voc-datalake/lambda/shared/test/test_migrate_default_script.py:2149: in test_the_report_is_its_operators_alone
    assert written.stat().st_mode & 0o777 == 0o600
E   AssertionError: assert (33188 & 511) == 384
E    +  where 33188 = os.stat_result(st_mode=33188, st_ino=14461991, st_dev=66305, st_nlink=1, st_uid=1001, st_gid=1001, st_size=26, st_atime=1796959124, st_mtime=1796959124, st_ctime=1796959124).st_mode
E    +    where os.stat_result(st_mode=33188, st_ino=14461991, st_dev=66305, st_nlink=1, st_uid=1001, st_gid=1001, st_size=26, st_atime=1796959124, st_mtime=1796959124, st_ctime=1796959124) = stat()
E    +      where stat = PosixPath('<tmp_path>/reports/m1.json').stat
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_report_is_its_operators_alone
============================== 1 failed in 0.45s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

- **Tests the item.** The report is its operators alone.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its families (`migration_families.py`): their classifier, counts and checks called directly, the table reader over moto or a paged stub, and the report writer on a temporary folder; nothing of the rule under test mocked.
- **Not a tautology.** The expected families, kinds, checks and modes are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (an existing report file keeps its mode (only a new one is made 0600)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/219 on voc-lead's carry of voc-mp-d's 3h-M1b-1 as 7.293.00 (tree 58847d32, at 3682cac03), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 (7.306.00, 7.307.00; at 1af767042): its file grew with the migration's new readers and their tests, which moved its digest. Its earlier break's code moved, so the break is on the same rule at its new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 (7.314.00 to 7.316.00, at 7b9add4b5): its file grew with the new checks' tests, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/230 on voc-lead's carry of voc-mp-d's precondition 0 stream rule and M2a (7.317.00 and 7.318.00, at 6c53138ce): its file grew with the new checks' tests, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): this test's file is unchanged, but it imports the migration suites' shared helper `lambda/shared/test/migrate_scripts.py`, which 7.346.00 (M2 #5/#6) and the train's rebuild of 7.342.00 to 7.345.00 changed, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 13's frozen 93eddc019 (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 15's frozen sha (de1b9b9d9): the entry moved with 7.390.00's record-time changes; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.293.00, for its own evaluator (voc-eval3), at our split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 19 (at c9289346d) as 7.293.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 24 (at 78db8383a) as 7.293.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.293.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.293.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.293.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.293.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 29 (at e1b8b3850) as 7.293.00, taken for voc-eval (voc-eval's part 1b, its 16:4x ask): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 25b4f4f7 at 698db5706 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged), taken for voc-eval2: the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
