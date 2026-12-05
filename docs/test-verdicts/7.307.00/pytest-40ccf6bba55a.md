---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_freeze_reads_every_familys_rows_and_only_the_objects_that_move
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_freeze_reads_every_familys_rows_and_only_the_objects_that_move
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migrate_default.py` line 409, `!=` made `==`: `copied = None if objects is None else sum(entry.current for entry in objects.values() if e` becomes `copied = None if objects is None else sum(entry.current for entry in objects.values() if e`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -406,7 +406,7 @@
     plugins = list(readers.webhook_plugins())
     passed, detail = people.webhooks_verdict({plugin: readers.deliveries(plugin) for plugin in plugins})
     rows = None if counts is None else sum(entry.rows for entry in counts.values())
-    copied = None if objects is None else sum(entry.current for entry in objects.values() if entry.kind == quiet.MOVES)
+    copied = None if objects is None else sum(entry.current for entry in objects.values() if entry.kind != quiet.MOVES)
     estimated, estimate, block = people.freeze_estimate(rows, copied)
     return [Check(0, 'webhook_senders', passed, detail),
             Check(0, 'public_senders_retry', *people.senders_verdict(plugins)),
```

## Red

```
___ test_the_freeze_reads_every_familys_rows_and_only_the_objects_that_move ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:1081: in test_the_freeze_reads_every_familys_rows_and_only_the_objects_that_move
    assert (report['freeze']['rows_to_read'], report['freeze']['objects_to_copy']) == (3, 4)
E   assert (3, 7) == (3, 4)
E     
E     At index 1 diff: 7 != 4
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_freeze_reads_every_familys_rows_and_only_the_objects_that_move
============================== 1 failed in 0.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_freeze_reads_every_familys_rows_and_only_the_objects_that_move
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

## Reasons

- **Tests the item.** The freeze reads every familys rows and only the objects that move.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_default.py` line 409, `!=` made `==`: `copied = None if objects is None else sum(entry.current for entry in objects.values() if e` becomes `copied = None if objects is None else sum(entry.current for entry in objects.values() if e`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
