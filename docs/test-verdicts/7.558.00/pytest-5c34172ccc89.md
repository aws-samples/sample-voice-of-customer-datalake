---
item: 7.558.00
test: voc-datalake/lambda/api/test/test_participant_links_race.py::test_a_link_route_racing_the_delete_answers_404_and_leaves_no_link
digest: 0f7b808228c86cd639be391c06d92a1bb713ad0d021b725f87b2b4d6cc3430c3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: 36dd9f74d
tree: cf4895b7ce939abe50d5cc610e1efd2a7e0a7352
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participant_links_race.py::test_a_link_route_racing_the_delete_answers_404_and_leaves_no_link
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 48 tree at 6e6183324 with its landing fix staged (tree efe02c90). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

POST /participants/projects/{id} links without reading the project again after its puts. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/participants_ask_routes.py b/voc-datalake/lambda/shared/participants_ask_routes.py
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -150,8 +150,7 @@
                             created_by=sub, workspace=None, reader=admin)
     # Read again after the puts (7.558.00): a delete begun since the read above takes no link it did not read.
     targets = [*(('LIST', list_id) for list_id in list_ids), *(('PERSON', person_id) for person_id in intake.person_ids)]
-    if not link_while_live(table, project_id, targets, sub, stands=lambda: deployment_project_stands(project_id)):
-        raise NotFoundError(PROJECT_NOT_FOUND)
+    link_while_live(table, project_id, targets, sub, stands=lambda: True)
     logger.info('Project participants linked', extra={'project_id': project_id, 'lists': len(list_ids),
                                                       'people': len(intake.person_ids)})
     # (the owner's privacy fix: the project's view names every linked person's email, a read of the deployment's
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participant_links_race.py F            [100%]
voc-datalake/lambda/api/test/test_participant_links_race.py:55: in test_a_link_route_racing_the_delete_answers_404_and_leaves_no_link
E   assert 200 == 404
FAILED voc-datalake/lambda/api/test/test_participant_links_race.py::test_a_link_route_racing_the_delete_answers_404_and_leaves_no_link
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `participants_ask_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participant_links_race.py .            [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participant_links_race.py .            [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participant_links_race.py .            [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A link route whose project's fence lands during its first put answers 404 and leaves no link.
- **real_path**: the participant links' own code (`lambda/shared/participants_lists.py`, the project delete in `lambda/shared/projects.py`, the link routes, `scripts/projects/` backfill, `migrate_copy.py`'s delta) through their real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 49 (at 36dd9f74d) as 7.558.00, for its own evaluator, voc-eval2: 7.564.00 added a test to this file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
