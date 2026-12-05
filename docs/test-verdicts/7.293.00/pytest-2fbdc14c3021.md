---
item: 7.293.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_report_is_its_operators_alone
digest: 66447bde118a3ca3b87f757e2da8a718bc4f1021f3a85d570de73de5ee865331
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-d/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
@@ -970,7 +970,7 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:1719: in test_the_report_is_its_operators_alone
E   AssertionError: assert (33188 & 511) == 384
E    +  where 33188 = os.stat_result(st_mode=33188, st_ino=11015871, st_dev=66305, st_nlink=1, st_uid=1001, st_gid=1001, st_size=26, st_atime=1796472888, st_mtime=1796472888, st_ctime=1796472888).st_mode
E    +    where os.stat_result(st_mode=33188, st_ino=11015871, st_dev=66305, st_nlink=1, st_uid=1001, st_gid=1001, st_size=26, st_atime=1796472888, st_mtime=1796472888, st_ctime=1796472888) = stat()
E    +      where stat = PosixPath('<tmp_path>/reports/m1.json').stat
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_report_is_its_operators_alone
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The report is its operators alone.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its families (`migration_families.py`): their classifier, counts and checks called directly, the table reader over moto or a paged stub, and the report writer on a temporary folder; nothing of the rule under test mocked.
- **Not a tautology.** The expected families, kinds, checks and modes are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (an existing report file keeps its mode (only a new one is made 0600)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/219 on voc-lead's carry of voc-mp-d's 3h-M1b-1 as 7.293.00 (tree 58847d32, at 3682cac03), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 (7.306.00, 7.307.00; at 1af767042): its file grew with the migration's new readers and their tests, which moved its digest. Its earlier break's code moved, so the break is on the same rule at its new place. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 (7.314.00 to 7.316.00, at 7b9add4b5): its file grew with the new checks' tests, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/230 on voc-lead's carry of voc-mp-d's precondition 0 stream rule and M2a (7.317.00 and 7.318.00, at 6c53138ce): its file grew with the new checks' tests, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
