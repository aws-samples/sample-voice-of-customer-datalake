---
item: 7.419.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_leftover_link_passes_and_a_reading_not_made_refuses
digest: ef884608b330605e1bc7ea64f2337ab2d107ba0658df0d21a4aa0742c8f817be
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: c9289346d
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

A reading not made (its cap reached) passes. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -712,1 +712,1 @@
-        return Check(0, 'no_deleted_project_links', False, _not_read(bound))
+        return Check(0, 'no_deleted_project_links', True, _not_read(bound))
```

## Red

```
_________ test_no_leftover_link_passes_and_a_reading_not_made_refuses __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:2287: in test_no_leftover_link_passes_and_a_reading_not_made_refuses
    assert (refused['status'], check['passed']) == ('refused', False)
E   AssertionError: assert ('refused', True) == ('refused', False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_leftover_link_passes_and_a_reading_not_made_refuses
============================== 1 failed in 0.73s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_leftover_link_passes_and_a_reading_not_made_refuses
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

- **tests_item**: with none left the check passes; with the reader's cap reached the dry run refuses and says why.
- **real_path**: M1's own dry run (`scripts/workspaces/migrate_default.py` `run_dry_run`, through the test's `_run`), its readers stand-ins, so its own `deleted_links_check` judges what the reader answers.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, projects, names, message and arguments are the test's literals or read from its mocks' calls, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and mocks, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
