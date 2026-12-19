---
item: 7.558.00
test: voc-datalake/lambda/shared/test/test_backfill_deleted_project_links_script.py::test_the_command_line_reads_both_tables_and_apply_needs_an_operator
digest: ceb3a2746e8ceccdbb8afe45911c1c480ce4c90a08a0aaa5b70c85fa57788edf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete removes its participant links (7.558.00, voc-mp-h, TENETS.md D5): the delete takes every link of
the project (its list's and people's `project_ids` forgotten first, so a rerun finishes), a link a writer puts while
the delete runs is taken back (each writer reads again whether the project stands), a delete stopped at its links stays
deleting and its retry finishes them, a workspace's delete never reaches the deployment's links; a backfill script
removes the links of deletes finished before this release, dry run first and `--apply` only with an operator and an
audit row; M3's delta copies a deleted project's links as a route of its own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_backfill_deleted_project_links_script.py::test_the_command_line_reads_both_tables_and_apply_needs_an_operator
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 48 tree at 6e6183324 with its landing fix staged (tree efe02c90). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The command line's --apply is not passed to the run, which stays a dry run. In the scratch tree:

```diff
--- a/voc-datalake/scripts/projects/backfill_deleted_project_links.py
+++ b/voc-datalake/scripts/projects/backfill_deleted_project_links.py
@@ -150,1 +150,1 @@
-    found = run(projects, participants_table(options, str(projects.name)), apply=options.apply)
+    found = run(projects, participants_table(options, str(projects.name)), apply=False)
```

## Red

```
_____ test_the_command_line_reads_both_tables_and_apply_needs_an_operator ______
<scratch>/voc-datalake/lambda/shared/test/test_backfill_deleted_project_links_script.py:112: in test_the_command_line_reads_both_tables_and_apply_needs_an_operator
    assert capsys.readouterr().out.strip() == (
E   AssertionError: assert '1 finished d...erator-sub-1)' == '1 finished d...erator-sub-1)'
E     
E     Skipping 39 identical leading characters in diff, use -v to show
E     -  link(s); 2 removed (run by operator-sub-1)
E     ?           ^
E     +  link(s); 0 removed (run by operator-sub-1)
E     ?           ^
FAILED <scratch>/voc-datalake/lambda/shared/test/test_backfill_deleted_project_links_script.py::test_the_command_line_reads_both_tables_and_apply_needs_an_operator
============================== 1 failed in 1.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_backfill_deleted_project_links_script.py::test_the_command_line_reads_both_tables_and_apply_needs_an_operator
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.86s ===============================
```

## Reasons

- **tests_item**: parse_args(['--apply']) exits; main --apply --operator returns 0 and prints '... 2 removed (run by operator-sub-1)'.
- **real_path**: the participant links' own code (`lambda/shared/participants_lists.py`, the project delete in `lambda/shared/projects.py`, the link routes, `scripts/projects/` backfill, `migrate_copy.py`'s delta) through their real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
