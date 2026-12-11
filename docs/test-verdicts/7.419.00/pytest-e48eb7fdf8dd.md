---
item: 7.419.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_leftover_link_passes_and_a_reading_not_made_refuses
digest: 5bd08622de4b0215e9c2c3c6adfc1f21ebd00c983a2c81b3734b72a6325b14f6
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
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

3h-M1 counts a deleted project's leftover review links, and names the sweep.
- `migration_people.deleted_project_links`: the review links registry (`DOCSHARE_IDS`, a link's sort key and its
  `project_id` only, in bounded pages) joined with each named project's `META` (its key, status and deletion mark only):
  the links whose project is a tombstone (a finished or a stopped delete) or missing, counted by project, never a
  link's id; the persona library's container, the marker and malformed rows left out.
- M1's dry run (`migrate_default.deleted_links_check`, precondition 0, `no_deleted_project_links`) refuses while any
  is left, by project, and names `scripts/projects/sweep_deleted_project_reviews.py`; a reading not made (its cap)
  refuses too.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_leftover_link_passes_and_a_reading_not_made_refuses
```

Every run below is this command, run from the root of a scratch tree checked out at c9289346d (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A reading not made (its cap reached) passes.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -712,7 +712,7 @@
     try:
         found = read(max_pages)
     except (quiet.CapReached, people.NotRead) as bound:
-        return Check(0, 'no_deleted_project_links', False, _not_read(bound))
+        return Check(0, 'no_deleted_project_links', True, _not_read(bound))
     if not found:
         return Check(0, 'no_deleted_project_links', True, 'no review link of a deleted project')
     first = ', '.join(list(found)[:FIRST_IDS])
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_no_leftover_link_passes_and_a_reading_not_made_refuses __________
voc-datalake/lambda/shared/test/test_migrate_default_script.py:2389: in test_no_leftover_link_passes_and_a_reading_not_made_refuses
    assert (refused['status'], check['passed']) == ('refused', False)
E   AssertionError: assert ('refused', True) == ('refused', False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_leftover_link_passes_and_a_reading_not_made_refuses
============================== 1 failed in 0.64s ===============================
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

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.59s ===============================
```

## Reasons

- **tests_item**: with none left the check passes; with the reader's cap reached the dry run refuses and says why.
- **real_path**: M1's own dry run (`scripts/workspaces/migrate_default.py` `run_dry_run`, through the test's `_run`), its readers stand-ins, so its own `deleted_links_check` judges what the reader answers.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, projects, names, message and arguments are the test's literals or read from its mocks' calls, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and mocks, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 24 (at 78db8383a) as 7.419.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.419.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.419.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.419.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.419.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 1ea02c5e at e1b8b3850 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 29 (at e1b8b3850) as 7.419.00: a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
