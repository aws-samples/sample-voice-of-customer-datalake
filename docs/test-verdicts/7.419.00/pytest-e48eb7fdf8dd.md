---
item: 7.419.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_leftover_link_passes_and_a_reading_not_made_refuses
digest: 40324e4cefa628c6253c1116ad7baf2dc655a52ebca2c06f4d2ed6e6a66933ac
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:2376: in test_no_leftover_link_passes_and_a_reading_not_made_refuses
E   AssertionError: assert ('refused', True) == ('refused', False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_leftover_link_passes_and_a_reading_not_made_refuses
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
